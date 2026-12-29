"""The one conversation of a talk: the public thread below its announcement."""

from threading import BoundedSemaphore

from django.core.cache import cache

from apps.fedi import conversation
from apps.fedi.errors import FediError

from .avatar import comment_ref
from .models import SlidePost

STATS_CACHE_SECONDS = 300  # the overview may lag behind the talk page
# Per process: a slow server must not tie up all web threads.
_fetching = BoundedSemaphore(2)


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
