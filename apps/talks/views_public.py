import io

import segno
from django.conf import settings
from django.db import connection
from django.db.models import Case, CharField, Count, When
from django.db.models.functions import Cast, Coalesce, Substr, TruncDate
from django.http import FileResponse, Http404, HttpResponse, HttpResponseNotModified
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.cache import patch_vary_headers
from django.utils.http import urlencode
from django.utils.translation import gettext

from . import (
    access,
    conversations,
    events,
    facets,
    grouping,
    hashtags,
    interactions,
    links,
    search,
    storage,
    videos,
)
from .filters import Filters
from .middleware import POLICY
from .models import MaterialOffer, Slide, SlidePost, Talk


def _published():
    # Same rule as Talk.when. Compared as text, "2009" comes before "2009-03".
    uploaded = TruncDate(Coalesce("origin__published_at", "current__published_at"))
    return (
        Talk.objects.filter(withdrawn_at__isnull=True, current__isnull=False)
        .select_related("current", "owner", "origin", "occasion")
        .prefetch_related("speakers")
        .annotate(
            slide_count=Count("current__slides"),
            day=Case(When(date__gt="", then="date"), default=Cast(uploaded, CharField())),
        )
        .annotate(year=Substr("day", 1, 4))
        .order_by("-day", "-current__published_at")
    )


SLIDE_HITS = 50  # the best slides shown one by one
ALL_HITS = 5000  # enough to find every matching talk


def _hits(query, talks, limit_to_talks):
    """Matching slides of these talks, best first: (slide id, talk id, position)."""
    only = [talk.pk for talk in talks] if limit_to_talks else None
    ids = search.search(query, limit=ALL_HITS, talks=only)
    known = {talk.pk for talk in talks}
    rows = {
        pk: row
        for pk, *row in Slide.objects.filter(pk__in=ids).values_list("pk", "version__talk_id", "position")
    }
    return [(pk, *rows[pk]) for pk in ids if pk in rows and rows[pk][0] in known]


def _matching_talks(talks, hits):
    """The talks with a hit, in their own order, each with its best slide."""
    best, count = {}, {}
    for _, talk_id, position in hits:
        best.setdefault(talk_id, position)
        count[talk_id] = count.get(talk_id, 0) + 1
    found = [talk for talk in talks if talk.pk in best]
    for talk in found:
        talk.hit, talk.hit_count = best[talk.pk], count[talk.pk]
    return found


def _matching_slides(talks, hits):
    """The best slides, ordered like their talks so that the groups come out in order."""
    by_id = {talk.pk: talk for talk in talks}
    order = {pk: place for place, pk in enumerate(by_id)}
    best = hits[:SLIDE_HITS]
    slides = Slide.objects.select_related("version").in_bulk([pk for pk, *_ in best])
    found = []
    for pk, talk_id, _ in sorted(best, key=lambda hit: order[hit[1]]):
        slides[pk].talk = by_id[talk_id]
        found.append(slides[pk])
    return found


def home(request):
    """Overview, search and filters; as a fragment only the results below the header."""
    query = request.GET.get("q", "").strip()[:200]
    talks = _published()
    filters = Filters(request.GET, talks)
    talks = filters.apply(talks)
    by, view = grouping.chosen(request.GET), grouping.view(request.GET)
    found, total = talks, 0
    if query:
        talks = list(talks)
        hits = _hits(query, talks, len(filters))
        total = len(hits)
        found = _matching_slides(talks, hits) if view == "folien" else _matching_talks(talks, hits)
    slides = bool(query) and view == "folien"
    switched = grouping.switched(request.GET)
    fragment = request.headers.get("X-Fragment")
    kept = filters.values | ({"filter": "1"} if filters.open else {}) | ({"q": query} if query else {})
    rest = {k: v for k, v in kept.items() if k != "q"} | ({"gruppe": by} if switched else {})
    talk_of = (lambda hit: hit.talk) if slides else (lambda talk: talk)
    server = (request.session.get("identity") or {}).get("base", "")
    groups = grouping.group(found, by, talk_of, server=server)
    context = {
        "query": query,
        "clear_url": reverse("home") + (f"?{urlencode(rest)}" if rest else ""),
        "talks": talks,
        "found": found,
        "slides": slides,
        "total": total,
        "shown": len(found),
        "filters": filters,
        "view": view,
        "group_by": by,
        "switched": switched,
        "switches": grouping.switches(by, view if query else grouping.DEFAULT_VIEW, kept, switched),
        "groups": groups,
        "headline": grouping.headline(by, switched, len(found), groups),
        "facets": facets.build(groups, by, talk_of),
    }
    response = render(request, "talks/_results.html" if fragment else "talks/home.html", context)
    # Both answers share one address; the back button must not show the bare fragment.
    patch_vary_headers(response, ["X-Fragment"])
    if fragment:
        response["Cache-Control"] = "no-store"
    return response


def profile(request, acct):
    talks = _published().filter(access.given_by(acct))
    if not talks:
        return render(request, "talks/profile.html", {"acct": acct, "talks": []}, status=404)
    known = interactions.person(acct)
    user, _sep, domain = acct.partition("@")
    url = known.get("url") or f"https://{domain}/@{user}"
    context = {"acct": acct, "talks": talks, "known": known.get("name", ""), "url": url}
    return render(request, "talks/profile.html", context)


def player(request, talk_id, number=None, position=1):
    try:
        talk, version, slide = access.public_slide(talk_id, number, position) if number else _current(talk_id)
    except access.Gone:
        return access.gone_response(request)
    args = [talk.pk, version.number]
    reel = []
    every = list(version.slides.all())
    for each in every:
        vector = storage.vector_path(version, each.position).exists()
        name = "slide-vector" if vector else "slide-light"
        number_of = gettext("Folie %(position)s") % {"position": each.position}
        alt = each.alt_text or f"{version.title}, {number_of}"
        reel.append({"src": reverse(name, args=[*args, each.position]), "alt": alt})
    total = len(reel)
    width, height = storage.slide_size(version, slide.position)
    drafts = request.session.get("drafts", {})
    offers = MaterialOffer.objects.filter(talk=talk, state=MaterialOffer.State.ACCEPTED)
    base = (request.session.get("identity") or {}).get("base", "")
    # Videos of the whole talk open the side column with their preview; the rest stays a link.
    talk_offers = [o for o in offers if o.slide_id is None]
    shown = [video for video in map(videos.preview, talk_offers) if video]
    talk_offers = [o for o in talk_offers if o not in [video["offer"] for video in shown]]
    event_tag = talk.occasion.hashtag if talk.occasion else ""
    names = {tag.casefold(): tag for tag in (talk.hashtag, event_tag) if tag}
    context = {
        "talk": talk,
        "version": version,
        "slide": slide,
        "collects": bool(talk.hashtag and (talk.status_base or settings.HASHTAG_SERVERS)),
        "hashtags": [(tag, hashtags.page_url(tag, base, talk.status_base)) for tag in names.values()],
        "total": total,
        "reel": reel,
        "current": reel[slide.position - 1],
        "width": width,
        "height": height,
        "previous": reverse("slide", args=[*args, position - 1]) if position > 1 else None,
        "next": reverse("slide", args=[*args, position + 1]) if position < total else None,
        "permalink": _permalink(*args, slide.position),
        "card_url": settings.PUBLIC_ORIGIN + reverse("slide-card", args=[*args, slide.position]),
        "slide_links": links.items([slide.text]),
        "talk_links": links.items([each.text for each in every]),
        "videos": shown,
        "talk_offers": talk_offers,
        "slide_offers": [o for o in offers if o.slide_id == slide.pk],
        "image_post": slide.posts.filter(kind=SlidePost.Kind.IMAGE).first(),
        "owner": access.is_owner(request, talk),
        "outdated": talk.current_id != version.pk,
        "reacted": request.session.get("reacted", {}).get(str(talk.pk), {}),
        "offer_draft": drafts.get(f"offer:{slide.pk}", ""),
        "offer_scope": drafts.get(f"offer-scope:{slide.pk}", "slide"),
    }
    response = render(request, "talks/player.html", context)
    if shown:  # the only frames the page may ever open: the players of these videos
        frames = " ".join(sorted({video["source"].origin for video in shown}))
        response["Content-Security-Policy"] = f"{POLICY}; frame-src {frames}"
    return response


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
    prefill = drafts.get(f"reply:{talk.pk}:{reply_to}") or "".join(f"@{m} " for m in mentions if m != me)
    template = "talks/_conversation.html" if request.headers.get("X-Fragment") else "talks/conversation.html"
    context = {
        "talk": talk,
        "version": version,
        "slide": slide,
        "thread": thread,
        "failed": failed,
        "items": items,
        "collected": conversations.collected(talk, thread),
        "owner": access.is_owner(request, talk),
        "moderator": access.is_owner(request, talk) or events.is_admin(request),
        "comments": conversations.comment_count(items),
        "target": target,
        "prefill": prefill,
        "reacted": request.session.get("reacted", {}).get(str(talk.pk), {}),
    }
    return render(request, template, context)


def stats(request, talk_id):
    """HTML fragment with the numbers for a card of the overview."""
    try:
        talk, _ = access.public_version(talk_id)
    except access.Gone:
        return HttpResponse(status=410)
    found = conversations.stats(talk)
    if found is None:
        return HttpResponse(status=503, headers={"Retry-After": "1"})
    return render(request, "talks/_stats.html", found)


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
        elif kind == "light":
            path = storage.light_path(version, slide.position)
            content_type = f"image/{path.suffix[1:]}"
        else:
            path = (storage.card_path if kind == "card" else storage.image_path)(version, slide.position)
            content_type = "image/png"
        response = FileResponse(path.open("rb"), content_type=content_type)
    response["ETag"] = etag
    response["Cache-Control"] = "no-cache"
    return response


def _permalink(talk_id, number, position):
    return settings.PUBLIC_ORIGIN + reverse("slide", args=[talk_id, number, position])


def video_picture(request, offer_id):
    """The kept preview picture of a video that is linked to a public talk."""
    offer = get_object_or_404(
        MaterialOffer,
        pk=offer_id,
        slide=None,
        state=MaterialOffer.State.ACCEPTED,
        talk__withdrawn_at__isnull=True,
        talk__current__isnull=False,
    )
    found = videos.picture(offer.link)
    if not found:
        raise Http404
    response = FileResponse(found[0].open("rb"), content_type=found[1])
    response["Cache-Control"] = "no-cache"
    return response


def slide_qr(request, talk_id, number, position, kind):
    """The permalink as a QR code: black on white with its quiet zone, so any camera reads it."""
    try:
        talk, version, slide = access.public_slide(talk_id, number, position)
    except access.Gone:
        return HttpResponse(status=410)
    code = segno.make(_permalink(talk.pk, version.number, slide.position), error="m", micro=False)
    out = io.BytesIO()
    # Without a fixed size the SVG has a viewBox and scales with the image element.
    options = {"xmldecl": False, "omitsize": True} if kind == "svg" else {"scale": 24}
    code.save(out, kind=kind, border=4, dark="#000", light="#fff", **options)
    response = HttpResponse(out.getvalue(), content_type="image/svg+xml" if kind == "svg" else "image/png")
    response["Cache-Control"] = "no-cache"
    return response


def slide_vector(request, talk_id, number, position):
    try:
        _, version, slide = access.public_slide(talk_id, number, position)
    except access.Gone:
        return HttpResponse(status=410)
    path = storage.vector_path(version, slide.position)
    try:
        etag = f'"{version.pk.hex}-{slide.position}-{path.stat().st_mtime_ns}"'
    except FileNotFoundError as error:
        raise Http404 from error
    if request.headers.get("If-None-Match") == etag:
        response = HttpResponseNotModified()
    else:
        response = vector_response(path)
    response["Content-Security-Policy"] = VECTOR_POLICY  # a 304 renews the stored headers
    response["ETag"] = etag
    response["Cache-Control"] = "no-cache"
    return response


VECTOR_POLICY = (
    "sandbox; default-src 'none'; img-src data:; style-src 'unsafe-inline'; frame-ancestors 'none'"
)


def vector_response(path):
    """Browsers run nothing in an <img>; the policy covers opening the address directly."""
    try:
        response = FileResponse(path.open("rb"), content_type="image/svg+xml")
    except FileNotFoundError as error:
        raise Http404 from error
    response["Content-Encoding"] = "gzip"
    response["Content-Security-Policy"] = VECTOR_POLICY
    return response


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM talks_talk")
        ok = settings.FILES_DIR.is_dir()
    except Exception:  # health endpoint must not leak details
        ok = False
    return HttpResponse("ok" if ok else "unavailable", status=200 if ok else 503, content_type="text/plain")
