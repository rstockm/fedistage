"""Actions with the visitor's own account. Nothing is sent without an explicit POST."""

import uuid
from urllib.parse import urlencode, urlparse

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods, require_POST

from apps.fedi import api, oauth, tokens
from apps.fedi.errors import FediError

from . import access, conversations, events, storage
from .models import Hidden, MaterialOffer, SlidePost
from .views_auth import begin, safe_next


def _authorize(request, need: str, target: str):
    """Ask for the missing right. The known account goes straight to its home server."""
    identity = request.session.get("identity")
    if identity:
        try:
            return begin(request, oauth.discover(oauth.parse_account(identity["acct"])), need, target)
        except oauth.NoOAuth as error:  # asking again would not help
            messages.error(request, str(error))
            return redirect(safe_next(request, target))
        except FediError as error:
            messages.error(request, str(error))
    return redirect(reverse("login") + "?" + urlencode({"need": need, "next": target}))


def _rejected(request, error: FediError) -> bool:
    """The home server no longer accepts the token: drop it, so consent can be asked again."""
    if error.status != 401:
        return False
    tokens.delete(request.session.pop("token_key", None))
    return True


def _remember(request, key: str, value: str) -> None:
    drafts = request.session.get("drafts", {})
    drafts[key] = value
    request.session["drafts"] = drafts


def _forget(request, key: str) -> None:
    drafts = request.session.get("drafts", {})
    drafts.pop(key, None)
    request.session["drafts"] = drafts


def _idempotency(request) -> str:
    return request.POST.get("key") or str(uuid.uuid4())


@require_POST
def react(request, talk_id):
    try:
        talk, _version = access.public_version(talk_id)
    except access.Gone:
        return access.gone_response(request)
    action = request.POST.get("action")
    back = request.POST.get("next") or reverse("talk", args=[talk.pk])
    if action not in ("like", "unlike", "boost", "unboost") or not talk.status_uri:
        return redirect("talk", talk.pk)
    need = "like" if action.endswith("like") else "boost"
    token = access.action_token(request, need)
    if not token:
        return _authorize(request, need, back)
    base = request.session["identity"]["base"]
    on = not action.startswith("un")
    try:
        status_id = api.resolve(base, token, talk.status_uri)
        (api.favourite if need == "like" else api.boost)(base, token, status_id, on)
    except FediError as error:
        if _rejected(request, error):
            return _authorize(request, need, back)
        messages.error(request, str(error))
    else:
        reacted = request.session.get("reacted", {})
        reacted.setdefault(str(talk.pk), {})[need] = on
        request.session["reacted"] = reacted
    return redirect(safe_next(request, back))


@require_POST
def announce(request, talk_id):
    try:
        talk, version = access.public_version(talk_id)
    except access.Gone:
        return access.gone_response(request)
    back = reverse("manage", args=[talk.pk])
    if not access.is_owner(request, talk) or talk.status_id:
        return redirect("talk", talk.pk)
    token = access.action_token(request, "announce")
    text = request.POST.get("text", "").strip()[:450]
    link = f"{settings.PUBLIC_ORIGIN}/p/{talk.pk}/"
    if not token:
        _remember(request, f"announce:{talk.pk}", text)
        return _authorize(request, "announce", back)
    base = request.session["identity"]["base"]
    if link not in text:
        text = f"{text}\n{link}".strip()
    try:
        post = api.post(base, token, text, language=version.language, idempotency_key=f"announce-{talk.pk}")
    except FediError as error:
        if _rejected(request, error):
            _remember(request, f"announce:{talk.pk}", text)
            return _authorize(request, "announce", back)
        messages.error(request, str(error))
        return redirect(back)
    talk.status_base, talk.status_id = base, post.id
    talk.status_uri, talk.status_url = post.uri, post.url
    talk.save(update_fields=["status_base", "status_id", "status_uri", "status_url"])
    messages.success(request, _("Angekündigt. Gespräch und Reaktionen sind jetzt verbunden."))
    return redirect("talk", talk.pk)


@require_http_methods(["GET", "POST"])
def post_image(request, talk_id, number, position):
    """Post one slide below the announcement: GET shows what would be sent, POST sends it."""
    try:
        talk, version, slide = access.public_slide(talk_id, number, position)
    except access.Gone:
        return access.gone_response(request)
    back = reverse("slide", args=[talk.pk, number, position])
    if not access.is_owner(request, talk) or not talk.status_id:
        return redirect(back)
    if slide.posts.filter(kind=SlidePost.Kind.IMAGE).exists():
        return redirect(back)
    text = f"{version.title} · {position}/{version.slides.count()}\n{settings.PUBLIC_ORIGIN + back}"
    description = slide.alt_text or slide.text[:900] or f"{version.title}, {position}"
    if request.method == "GET":
        context = {"talk": talk, "version": version, "slide": slide, "text": text, "back": back}
        context |= {"description": description, "acct": request.user.username}
        return render(request, "talks/post_image.html", context)
    preview = request.path
    token = access.action_token(request, "image")
    if not token:
        return _authorize(request, "image", preview)
    base = request.session["identity"]["base"]
    if urlparse(base).netloc != urlparse(talk.status_base).netloc:
        messages.error(request, _("Bitte das Konto verwenden, das den Vortrag angekündigt hat."))
        return redirect(preview)
    try:
        media = api.upload_image(base, token, storage.image_path(version, position), description)
        post = api.post(
            base,
            token,
            text,
            reply_to=talk.status_id,
            media_ids=[media],
            language=version.language,
            # Row numbers repeat after a reset or restore; the version id is unique across installations.
            idempotency_key=f"image-{version.pk}-{position}",
        )
    except FediError as error:
        if _rejected(request, error):
            return _authorize(request, "image", preview)
        messages.error(request, str(error))
        return redirect(preview)
    SlidePost.objects.get_or_create(
        uri=post.uri, defaults={"slide": slide, "kind": SlidePost.Kind.IMAGE, "url": post.url}
    )
    messages.success(request, _("Die Folie ist als Bild gepostet."))
    return redirect(back)


@require_POST
def reply(request, talk_id, number, position):
    try:
        talk, version, slide = access.public_slide(talk_id, number, position)
    except access.Gone:
        return access.gone_response(request)
    back = reverse("slide", args=[talk.pk, number, position])
    text = request.POST.get("text", "").strip()[:2000]
    parent_uri = request.POST.get("parent", "")
    if not talk.status_id or not text:
        return redirect(back)
    draft_key = f"reply:{talk.pk}:{parent_uri}"
    query = urlencode({"an": parent_uri}) if parent_uri else ""
    back_to_form = f"{back}?{query}#gespraech" if query else f"{back}#gespraech"
    token = access.action_token(request, "reply")
    if not token:
        _remember(request, draft_key, text)
        return _authorize(request, "reply", back_to_form)

    thread, failed = conversations.load(talk)
    if failed or thread is None:
        _remember(request, draft_key, text)
        messages.error(request, _("Das Gespräch ist gerade nicht erreichbar. Dein Text bleibt erhalten."))
        return redirect(back_to_form)
    if parent_uri:
        if parent_uri not in {post.uri for post in thread.replies}:
            _remember(request, f"reply:{talk.pk}:", text)  # keep the text for a new target
            messages.error(request, _("Der beantwortete Beitrag ist nicht mehr öffentlich."))
            return redirect(back + "#gespraech")
    base = request.session["identity"]["base"]
    try:
        local_id = api.resolve(base, token, parent_uri or talk.status_uri)
        api.post(
            base,
            token,
            text,
            reply_to=local_id,
            language=version.language,
            idempotency_key=_idempotency(request),
        )
    except FediError as error:
        _remember(request, draft_key, text)
        if _rejected(request, error):
            return _authorize(request, "reply", back_to_form)
        messages.error(request, str(error))
        return redirect(back_to_form)
    _forget(request, draft_key)
    messages.success(request, _("Deine Antwort ist gesendet."))
    return redirect(back + "#gespraech")


@require_POST
def offer(request, talk_id, number, position):
    try:
        talk, _version, slide = access.public_slide(talk_id, number, position)
    except access.Gone:
        return access.gone_response(request)
    back = reverse("slide", args=[talk.pk, number, position])
    link = request.POST.get("link", "").strip()[:1000]
    parsed = urlparse(link)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username:
        messages.error(request, _("Bitte einen öffentlichen https-Link angeben."))
        return redirect(back + "#material")
    identity = request.session.get("identity")
    if not identity:
        _remember(request, f"offer:{slide.pk}", link)
        _remember(request, f"offer-scope:{slide.pk}", request.POST.get("scope", "slide"))
        return _authorize(request, "offer", back + "#material")
    state = MaterialOffer.State.ACCEPTED if access.is_owner(request, talk) else MaterialOffer.State.PENDING
    MaterialOffer.objects.get_or_create(
        talk=talk,
        slide=slide if request.POST.get("scope") == "slide" else None,
        sender_acct=identity["acct"],
        link=link,
        defaults={"sender_url": identity["url"], "state": state},
    )
    _forget(request, f"offer:{slide.pk}")
    _forget(request, f"offer-scope:{slide.pk}")
    if state == MaterialOffer.State.ACCEPTED:
        messages.success(request, _("Der Link ist verknüpft."))
    else:
        messages.success(request, _("Dein Vorschlag ist nur für die Vortragenden sichtbar."))
    return redirect(back + "#material")


@require_POST
def decide_offer(request, offer_id):
    identity = request.session.get("identity") or {}
    visible = Q(sender_acct=identity.get("acct", ""))
    if request.user.is_authenticated:
        visible |= Q(talk__owner=request.user)
    item = get_object_or_404(MaterialOffer.objects.filter(visible), pk=offer_id)
    action = request.POST.get("action")
    if action == "accept" and access.is_owner(request, item.talk):
        item.state = MaterialOffer.State.ACCEPTED
        item.save(update_fields=["state"])
    elif action == "remove":
        item.delete()
    return redirect(safe_next(request, request.POST.get("next", "")))


@require_POST
def hide(request, talk_id):
    """Keep a post or account away from the hashtag of a talk, or bring it back."""
    try:
        talk, _version = access.public_version(talk_id)
    except access.Gone:
        return access.gone_response(request)
    if not (access.is_owner(request, talk) or events.is_admin(request)):
        raise PermissionDenied
    kind = request.POST.get("kind")
    value = (
        request.POST.get("uri", "") if kind == Hidden.Kind.POST else request.POST.get("acct", "").casefold()
    )
    back = safe_next(request, request.POST.get("next", "") or reverse("talk", args=[talk.pk]))
    if kind not in Hidden.Kind.values or not value or len(value) > 500:
        return redirect(back)
    if "show" in request.POST:
        Hidden.objects.filter(talk=talk, kind=kind, value=value).delete()
        messages.success(request, _("Wird wieder gezeigt."))
    else:
        Hidden.objects.get_or_create(talk=talk, kind=kind, value=value)
        messages.success(request, _("Ausgeblendet. Beim Hashtag kannst du das zurücknehmen."))
    return redirect(back)
