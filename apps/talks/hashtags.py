"""Hashtags of talks and events: what Mastodon accepts, and suggestions from a title.

Plain rules without any service. They only suggest; the speaker chooses.
"""

import re
from urllib.parse import quote

from django.conf import settings
from django.utils.translation import gettext as _

MAX_LENGTH = 100
SHORT = 24  # longer suggestions are hard to type

# Mastodon takes letters, digits and "_", but not digits alone.
_VALID = re.compile(rf"(?=.*[^\W\d_])\w{{1,{MAX_LENGTH}}}")
_STOP = frozenset(
    "der die das den dem des ein eine einen einem einer eines und oder aber ist sind war wird werden wurde "
    "nicht mit für von vom zu zum zur auf aus bei im in am an als auch wie was wer wo warum wann über unter "
    "nach vor durch gegen ohne um wir ich sie er es du ihr uns unser unsere man sich so noch nur mehr kann "
    "können soll sollen muss müssen haben hat gibt the a an and or of to is are was with for on at by from "
    "this that we you it be not how what why who when where can our your us do does its as into".split()
)


class InvalidHashtag(ValueError):
    """Carries a German message that is shown to the person."""


def clean(text: str) -> str:
    """The tag without '#', empty if nothing is entered."""
    tag = text.strip().removeprefix("#")
    if tag and not _VALID.fullmatch(tag):
        raise InvalidHashtag(_("Ein Hashtag besteht aus Buchstaben, Ziffern und „_“, nicht nur aus Ziffern."))
    return tag


def _words(text: str) -> list[str]:
    return [w[0].upper() + w[1:] for w in re.findall(r"\w+", text) if w.casefold() not in _STOP]


def _joined(words: list[str]) -> str:
    tag = ""
    for word in words:
        if tag and len(tag + word) > SHORT:
            break
        tag += word
    return tag


def suggest(title: str, event_tag: str = "") -> list[str]:
    """Up to three tags: the first words of the heading, its longest word, and one with the event."""
    title = re.sub(r"\(.*?\)", " ", title)
    head = re.split(r"[:|?!]\s*|\s[-–—]\s|\.\s", title.strip())[0]
    words = _words(head) or _words(title)
    if not words:
        return []
    longest = max(words, key=len)
    found = [_joined(words), longest if len(longest) >= 8 else ""]
    if event_tag:
        found.append(longest + event_tag)
    if len(words) == 1:
        found.reverse()  # a single word is likely used for other things too
    valid = [tag for tag in found if len(tag) <= 40 and _VALID.fullmatch(tag)]
    return list(dict.fromkeys(valid))[:3]


def page_url(tag: str, *servers: str) -> str:
    """The wall of posts for a tag; without a wall, the tag page of the first known server.

    The servers are the visitor's, the speaker's or the operator's. The wall keeps its own:
    it reads anonymously, which some home servers refuse.
    """
    wall = settings.HASHTAG_WALL_URL
    if tag and wall:
        return f"{wall}{'&' if '?' in wall else '?'}hashtags={quote(tag)}"
    server = next((s for s in (*servers, *settings.HASHTAG_SERVERS) if s), "")
    return f"{server}/tags/{quote(tag)}" if tag and server else ""
