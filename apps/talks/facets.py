"""The capsules of the selection window: one per group that the overview shows."""

from typing import NamedTuple

from django.urls import reverse
from django.utils.http import urlencode

from . import interactions
from .avatar import comment_ref


class Facet(NamedTuple):
    number: int  # place of the group on the page, the target of the jump
    label: str
    name: str
    interactions: int
    count: int
    cover: object  # the latest talk
    avatar: str
    initial: str  # only for people
    rest: bool
    known: str  # display name of a person


def _interactions(talk, collected: dict) -> int:
    origin = getattr(talk, "origin", None)
    imported = origin.likes + origin.downloads if origin else 0
    return imported + collected.get(str(talk.pk), {}).get("n", 0)


def build(groups, by: str, talk_of=lambda item: item) -> list[Facet]:
    data = interactions.read()
    found = []
    for number, group in enumerate(groups, start=1):
        # Hits of one talk count once; talks arrive newest first.
        talks = list({talk_of(item).pk: talk_of(item) for item in group.talks}.values())
        name, avatar, initial = group.label, "", ""
        if by == "person":
            acct = group.account
            name, initial = f"@{acct.partition('@')[0]}", acct[:1].upper()
            url = data["people"].get(acct, {}).get("avatar")
            if url:
                avatar = f"{reverse('comment-avatar')}?{urlencode({'ref': comment_ref(url)})}"
        total = sum(_interactions(talk, data["talks"]) for talk in talks)
        found.append(
            Facet(
                number,
                group.label,
                name,
                total,
                len(talks),
                talks[0],
                avatar,
                initial,
                group.rest,
                group.known,
            )
        )
    if by != "jahr":
        found.sort(key=lambda facet: (facet.rest, -facet.interactions, -facet.count))
    return found
