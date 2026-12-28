"""Attach the public thread of the announcement post to fixed slides."""

from apps.fedi import conversation
from apps.fedi.errors import FediError

from .avatar import comment_ref
from .models import SlidePost


def load(talk):
    """Return (conversation or None, error flag)."""
    if not talk.status_id:
        return None, False
    try:
        return conversation.load(talk.status_base, talk.status_id), False
    except FediError:
        return None, True


def annotate(talk, thread) -> list[dict]:
    """Each reply with the slide of its branch and whether it is a slide picture post."""
    posts = {
        post.uri: post
        for post in SlidePost.objects.filter(slide__version__talk=talk).select_related("slide__version")
    }
    slide_of: dict[str, object] = {}
    items = []
    for reply in thread.replies:  # tree order: parents come first
        own = posts.get(reply.uri)
        slide = own.slide if own else slide_of.get(reply.parent_uri)
        slide_of[reply.uri] = slide
        items.append(
            {
                "post": reply,
                "slide": slide,
                "avatar_ref": comment_ref(reply.avatar) if reply.avatar else "",
                "is_image": bool(own and own.kind == SlidePost.Kind.IMAGE),
                "indent": min(reply.depth, 6) - 1,
            }
        )
    return items


def comment_count(items) -> int:
    return sum(1 for item in items if not item["is_image"])
