"""The conversation of a talk: the thread below its announcement, and posts under its hashtag."""

import hashlib
from datetime import date, datetime, time, timedelta
from threading import BoundedSemaphore

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.fedi import conversation, hashtags
from apps.fedi.errors import FediError

from .avatar import comment_ref
from .models import Hidden, SlidePost, Version

STATS_CACHE_SECONDS = 300  # the overview may lag behind the talk page
# Per process: a slow server must not tie up all web threads.
_fetching = BoundedSemaphore(2)
_collecting = BoundedSemaphore(2)


def load(talk):
    """Return (conversation or None, error flag)."""
    if not talk.status_id:
        return None, False
    try:
        return conversation.load(talk.status_base, talk.status_id), False
    except FediError:
        return None, True


def stats(talk) -> dict | None:
    """Likes, boosts and comments of the talk for the overview.

    Empty if unknown, None if too many are being fetched: ask again shortly.
    """
    if not talk.status_id:
        return {}
    key = f"talk:stats:{talk.pk}:{talk.status_id}"
    found = cache.get(key)
    if found is None:
        if not _fetching.acquire(blocking=False):
            return None
        try:
            found = _fetch_stats(talk)
        finally:
            _fetching.release()
        cache.set(key, found, STATS_CACHE_SECONDS)
    return found


def _fetch_stats(talk) -> dict:
    try:
        thread = conversation.load(talk.status_base, talk.status_id, brief=True)
    except FediError:
        return {}  # remembered too, so that an unreachable server is not asked for every visitor
    pictures = slide_pictures(talk)
    return {
        "likes": thread.root.favourites,
        "boosts": thread.root.boosts,
        "comments": sum(1 for reply in thread.replies if reply.uri not in pictures),
    }


def slide_pictures(talk) -> dict:
    """The speaker's slide pictures: post address to slide."""
    posts = SlidePost.objects.filter(slide__version__talk=talk, kind=SlidePost.Kind.IMAGE)
    return {post.uri: post.slide for post in posts.select_related("slide__version")}


def annotate(talk, thread) -> list[dict]:
    """Each reply; the speaker's slide pictures carry their slide."""
    pictures = slide_pictures(talk)
    return [
        {
            "post": reply,
            "picture_of": pictures.get(reply.uri),
            "avatar_ref": comment_ref(reply.avatar) if reply.avatar else "",
            "indent": min(reply.depth, 6) - 1,
        }
        for reply in thread.replies  # tree order: parents come first
    ]


def comment_count(items) -> int:
    return sum(1 for item in items if not item["picture_of"])


def _since(talk) -> datetime:
    """From the day before the talk, otherwise from the day it was first published here."""
    if talk.date:
        first = date.fromisoformat((talk.date + "-01-01")[:10]) - timedelta(days=1)
        return timezone.make_aware(datetime.combine(first, time.min))
    published = talk.versions.filter(state=Version.State.PUBLISHED).order_by("number")
    day = timezone.localdate(published.values_list("published_at", flat=True)[0])
    return timezone.make_aware(datetime.combine(day, time.min))


def collected(talk, thread) -> dict | None:
    """Posts under the hashtag of the talk that are not already part of its thread.

    None if the talk has no hashtag or there is no server to ask. Nothing is stored.
    """
    servers = [s for s in (talk.status_base, *settings.HASHTAG_SERVERS) if s]
    if not talk.hashtag or not servers:
        return None
    since = _since(talk)
    asked = "\n".join([str(talk.pk), talk.hashtag, since.isoformat(), *servers])
    key = "talk:hashtag:" + hashlib.sha256(asked.encode()).hexdigest()
    posts = cache.get(key)
    if posts is None:
        if not _collecting.acquire(blocking=False):
            return {"items": [], "busy": True}
        try:
            posts = hashtags.load(servers, talk.hashtag, since)
        except FediError:
            posts = False  # remembered too, so that unreachable servers are not asked every time
        finally:
            _collecting.release()
        cache.set(key, posts, settings.HASHTAG_CACHE_SECONDS)
    if posts is False:
        return {"items": [], "failed": True}
    shown = {talk.status_uri, *slide_pictures(talk)}
    if thread:
        shown.update(reply.uri for reply in thread.replies)
    hidden = set(talk.hidden.values_list("kind", "value"))
    items = [
        {"post": post, "avatar_ref": comment_ref(post.avatar) if post.avatar else ""}
        for post in posts
        if post.uri not in shown
        and (Hidden.Kind.POST, post.uri) not in hidden
        and (Hidden.Kind.ACCOUNT, post.acct.casefold()) not in hidden
    ]
    return {"items": items, "failed": False}
