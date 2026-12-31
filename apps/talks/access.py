"""Visibility rules and the session-bound Fediverse identity."""

from django.db.models import Exists, OuterRef, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from apps.fedi import tokens

from .models import Slide, Speaker, Talk, Version

# Tasks that only need to know who somebody is.
IDENTITY = ("upload", "offer", "consent")
# Scopes requested per task. Like, boost and reply share one consent; images are asked separately.
REACT = ["profile", "read:search", "write:favourites", "write:statuses"]
NEEDS = {
    "upload": ["profile"],
    "offer": ["profile"],
    "consent": ["profile"],
    "like": REACT,
    "boost": REACT,
    "reply": REACT,
    "announce": ["profile", "write:statuses"],
    "image": ["profile", "write:statuses", "write:media"],
}


def known_talks(user_id):
    """Talks whose event and tags may be offered to this person: published ones and their own."""
    return Talk.objects.filter(Q(current__isnull=False, withdrawn_at__isnull=True) | Q(owner=user_id))


def given_by(acct: str) -> Q:
    """Talks of this account: uploaded, or linked as co-speaker."""
    # A subquery: a join would multiply the counted slides.
    linked = Speaker.objects.filter(talk=OuterRef("pk"), acct=acct, state__in=Speaker.PUBLIC)
    return Q(owner__username=acct) | Q(Exists(linked))


class Gone(Exception):
    pass


def gone_response(request):
    return render(request, "talks/gone.html", status=410)


def public_version(talk_id, number=None) -> tuple[Talk, Version]:
    talk = get_object_or_404(
        Talk.objects.select_related("owner", "current", "origin", "occasion"), pk=talk_id
    )
    if talk.current is None:
        raise Http404
    if talk.withdrawn_at:
        raise Gone
    if number is None:
        return talk, talk.current
    return talk, get_object_or_404(Version, talk=talk, number=number, state=Version.State.PUBLISHED)


def public_slide(talk_id, number, position) -> tuple[Talk, Version, Slide]:
    talk, version = public_version(talk_id, number)
    return talk, version, get_object_or_404(Slide, version=version, position=position)


def is_owner(request, talk) -> bool:
    return request.user.is_authenticated and talk.owner_id == request.user.pk


def may_delete(request, talk) -> bool:
    return is_owner(request, talk) or (request.user.is_authenticated and request.user.is_staff)


def action_token(request, need: str) -> str | None:
    """Return a live token that covers the need and belongs to the current identity."""
    identity = request.session.get("identity")
    stored = tokens.load(request.session.get("token_key") or "")
    if not identity or not stored or request.session.get("token_base") != identity["base"]:
        return None
    token, scopes = stored
    if not all(covers(scopes, scope) for scope in NEEDS[need]):
        return None
    return token


def covers(granted, wanted: str) -> bool:
    if wanted == "profile":
        return any(scope in granted for scope in ("profile", "read:accounts", "read"))
    return wanted in granted or wanted.partition(":")[0] in granted  # `write` includes `write:media`
