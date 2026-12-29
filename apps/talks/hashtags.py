"""Hashtags of events: what Mastodon accepts, and where a tag leads."""

import re
from urllib.parse import quote

from django.utils.translation import gettext as _

MAX_LENGTH = 100

# Mastodon takes letters, digits and "_", but not digits alone.
_VALID = re.compile(rf"(?=.*[^\W\d_])\w{{1,{MAX_LENGTH}}}")


class InvalidHashtag(ValueError):
    """Carries a German message that is shown to the person."""


def clean(text: str) -> str:
    """The tag without '#', empty if nothing is entered."""
    tag = text.strip().removeprefix("#")
    if tag and not _VALID.fullmatch(tag):
        raise InvalidHashtag(_("Ein Hashtag besteht aus Buchstaben, Ziffern und „_“, nicht nur aus Ziffern."))
    return tag


def page_url(tag: str, *servers: str) -> str:
    """The tag on the first known server: the visitor's or the speaker's."""
    server = next((s for s in servers if s), "")
    return f"{server}/tags/{quote(tag)}" if tag and server else ""
