from django.conf import settings
from django.db import connection
from django.db.models import Case, CharField, Count, When
from django.db.models.functions import Cast, Coalesce, Substr, TruncDate
from django.http import FileResponse, HttpResponse, HttpResponseNotModified
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.cache import patch_vary_headers

from . import access, conversations, grouping, search, storage
from .filters import Filters
from .models import MaterialOffer, Slide, SlidePost, Talk


def _published():
    # Same rule as Talk.when. Compared as text, "2009" comes before "2009-03".
    uploaded = TruncDate(Coalesce("origin__published_at", "current__published_at"))
    return (
        Talk.objects.filter(withdrawn_at__isnull=True, current__isnull=False)
        .select_related("current", "owner", "origin")
        .annotate(
            slide_count=Count("current__slides"),
            day=Case(When(date__gt="", then="date"), default=Cast(uploaded, CharField())),
        )
        .annotate(year=Substr("day", 1, 4))
        .order_by("-day", "-current__published_at")
    )


def home(request):
    """Overview, search and filters; as a fragment only the results below the header."""
    query = request.GET.get("q", "").strip()[:200]
    talks = _published()
    filters = Filters(request.GET, talks)
    talks = filters.apply(talks)
    hits = None
    if query:
        ids = search.search(query, talks=talks.values_list("pk", flat=True) if len(filters) else None)
        found = Slide.objects.select_related("version__talk__current", "version__talk__origin").in_bulk(ids)
        hits = [found[pk] for pk in ids if pk in found and not found[pk].version.talk.withdrawn_at]
    fragment = request.headers.get("X-Fragment")
    by = grouping.chosen(request.GET)
    kept = filters.values | ({"filter": "1"} if filters.open else {})
    context = {
        "query": query,
        "hits": hits,
        "talks": talks,
        "filters": filters,
        "group_by": by,
        "groupings": grouping.choices(by, kept),
        "groups": [] if query else grouping.group(talks, by),
    }
    response = render(request, "talks/_results.html" if fragment else "talks/home.html", context)
    # Both answers share one address; the back button must not show the bare fragment.
    patch_vary_headers(response, ["X-Fragment"])
    if fragment:
        response["Cache-Control"] = "no-store"
    return response


def profile(request, acct):
    talks = _published().filter(owner__username=acct)
    if not talks:
        return render(request, "talks/profile.html", {"acct": acct, "talks": []}, status=404)
    return render(request, "talks/profile.html", {"acct": acct, "talks": talks})


def player(request, talk_id, number=None, position=1):
    try:
        talk, version, slide = access.public_slide(talk_id, number, position) if number else _current(talk_id)
    except access.Gone:
        return access.gone_response(request)
    total = version.slides.count()
    args = [talk.pk, version.number]
    drafts = request.session.get("drafts", {})
    offers = MaterialOffer.objects.filter(talk=talk, state=MaterialOffer.State.ACCEPTED)
    context = {
        "talk": talk,
        "version": version,
        "slide": slide,
        "total": total,
        "previous": reverse("slide", args=[*args, position - 1]) if position > 1 else None,
        "next": reverse("slide", args=[*args, position + 1]) if position < total else None,
        "permalink": settings.PUBLIC_ORIGIN + reverse("slide", args=[*args, slide.position]),
        "card_url": settings.PUBLIC_ORIGIN + reverse("slide-card", args=[*args, slide.position]),
        "talk_offers": [o for o in offers if o.slide_id is None],
        "slide_offers": [o for o in offers if o.slide_id == slide.pk],
        "image_post": slide.posts.filter(kind=SlidePost.Kind.IMAGE).first(),
        "owner": access.is_owner(request, talk),
        "outdated": talk.current_id != version.pk,
        "reacted": request.session.get("reacted", {}).get(str(talk.pk), {}),
        "offer_draft": drafts.get(f"offer:{slide.pk}", ""),
        "offer_scope": drafts.get(f"offer-scope:{slide.pk}", "slide"),
    }
    return render(request, "talks/player.html", context)


def _current(talk_id):
    talk, version = access.public_version(talk_id)
    return talk, version, get_object_or_404(Slide, version=version, position=1)


def slides(request, talk_id, number):
    """All slides of a version: fragment for the overview, standalone page without script."""
    try:
        talk, version = access.public_version(talk_id, number)
    except access.Gone:
        return access.gone_response(request)
    template = "talks/_carpet.html" if request.headers.get("X-Fragment") else "talks/slides.html"
    return render(request, template, {"talk": talk, "version": version, "slides": version.slides.all()})


def conversation(request, talk_id, number, position):
    """HTML fragment (or standalone page without script) with counts and the thread."""
    try:
        talk, version, slide = access.public_slide(talk_id, number, position)
    except access.Gone:
        return access.gone_response(request)
    thread, failed = conversations.load(talk)
    items = conversations.annotate(talk, thread) if thread else []
    show_all = request.GET.get("alle") == "1"
    visible = items if show_all else [i for i in items if i["slide"] and i["slide"].pk == slide.pk]
    drafts = request.session.get("drafts", {})
    reply_to = request.GET.get("an", "")
    target = next((i["post"] for i in items if i["post"].uri == reply_to), None)
    presenter = thread.root if thread else None
    mentions = []
    if target:
        mentions.append(target.acct)
    if presenter and presenter.acct not in mentions:
        mentions.append(presenter.acct)
    me = (request.session.get("identity") or {}).get("acct")
    prefill = drafts.get(f"reply:{slide.pk}:{reply_to}") or "".join(f"@{m} " for m in mentions if m != me)
    template = "talks/_conversation.html" if request.headers.get("X-Fragment") else "talks/conversation.html"
    context = {
        "talk": talk,
        "version": version,
        "slide": slide,
        "thread": thread,
        "failed": failed,
        "items": visible,
        "show_all": show_all,
        "comments": conversations.comment_count(items),
        "slide_comments": conversations.comment_count(visible),
        "target": target,
        "prefill": prefill,
        "reacted": request.session.get("reacted", {}).get(str(talk.pk), {}),
        "has_image_post": slide.posts.filter(kind=SlidePost.Kind.IMAGE).exists(),
    }
    return render(request, template, context)


def slide_image(request, talk_id, number, position, kind):
    try:
        _, version, slide = access.public_slide(talk_id, number, position)
    except access.Gone:
        return HttpResponse(status=410)
    etag = f'"{version.pk.hex}-{slide.position}-{kind}"'
    if request.headers.get("If-None-Match") == etag:
        response = HttpResponseNotModified()
    else:
        if kind == "thumb":
            path, content_type = storage.thumbnail(version, slide.position), "image/webp"
        else:
            path = (storage.card_path if kind == "card" else storage.image_path)(version, slide.position)
            content_type = "image/png"
        response = FileResponse(path.open("rb"), content_type=content_type)
    response["ETag"] = etag
    response["Cache-Control"] = "no-cache"
    return response


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM talks_talk")
        ok = settings.FILES_DIR.is_dir()
    except Exception:  # health endpoint must not leak details
        ok = False
    return HttpResponse("ok" if ok else "unavailable", status=200 if ok else 503, content_type="text/plain")
