"""The one conversation of a talk: the public thread below its announcement."""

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
    """Each reply; the speaker's slide pictures carry their slide."""
    pictures = {
        post.uri: post.slide
        for post in SlidePost.objects.filter(
            slide__version__talk=talk, kind=SlidePost.Kind.IMAGE
        ).select_related("slide__version")
    }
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
