"""Groups of the overview. A talk with several tags stands in each of its groups."""

from typing import NamedTuple

from django.urls import reverse
from django.utils.http import urlencode
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, npgettext

from . import hashtags, interactions

DEFAULT = "jahr"
CHOICES = {
    "jahr": gettext_lazy("Jahre"),
    "person": gettext_lazy("Personen"),
    "veranstaltung": gettext_lazy("Veranstaltungen"),
    "schlagwort": gettext_lazy("Schlagworte"),
}


class Group(NamedTuple):
    label: str
    url: str  # profile of a person or page of an event, otherwise empty
    talks: list
    hashtag: str = ""  # of an event, without "#"
    hashtag_url: str = ""
    rest: bool = False  # without event or tag
    account: str = ""  # of a person, without leading "@"
    known: str = ""  # display name of the account


# A search shows its hits as talks or as single slides.
VIEWS = {"vortraege": gettext_lazy("Vorträge"), "folien": gettext_lazy("Folien")}
DEFAULT_VIEW = "vortraege"


def view(params) -> str:
    value = params.get("ansicht", "")
    return value if value in VIEWS else DEFAULT_VIEW


def chosen(params) -> str:
    value = params.get("gruppe", "")
    return value if value in CHOICES else DEFAULT


def switched(params) -> bool:
    """Whether a grouping was ever chosen; from then on the address names it, years included."""
    return params.get("gruppe", "") in CHOICES


def switches(by: str, shown: str, params: dict, explicit: bool = False) -> dict:
    """Grouping and view switch: each address keeps search word, filters and the other choice."""
    chosen_now = {"gruppe": by, "ansicht": shown}
    defaults = {"gruppe": DEFAULT, "ansicht": DEFAULT_VIEW}

    def switch(key, options):
        found = []
        for name, label in options.items():
            wanted = chosen_now | {key: name}
            query = params | {
                k: v for k, v in wanted.items() if v != defaults[k] or (explicit and k == "gruppe")
            }
            url = reverse("home") + (f"?{urlencode(query)}" if query else "")
            found.append({"name": name, "label": label, "url": url, "current": name == chosen_now[key]})
        return {"key": key, "default": defaults[key], "choices": found}

    return {"gruppe": switch("gruppe", CHOICES), "ansicht": switch("ansicht", VIEWS)}


def headline(by: str, explicit: bool, talks: int, groups: list[Group]) -> tuple[int, str]:
    """Number and unit of the overview heading: talks at first, after a choice the groups."""
    n = sum(not group.rest for group in groups) if explicit else talks
    if not explicit:
        return n, npgettext("headline", "Vortrag", "Vorträge", n)
    if by == "person":
        return n, npgettext("headline", "Person", "Personen", n)
    if by == "veranstaltung":
        return n, npgettext("headline", "Veranstaltung", "Veranstaltungen", n)
    if by == "schlagwort":
        return n, npgettext("headline", "Schlagwort", "Schlagworte", n)
    return n, npgettext("headline", "Jahr", "Jahre", n)


def _names(talk, by: str) -> list[str]:
    if by == "jahr":
        return [talk.year]
    if by == "person":
        return [talk.owner.username, *(person.acct for person in talk.co_speakers if person.acct)]
    if by == "veranstaltung":
        return [talk.event] if talk.event else []
    return talk.tag_list


def group(items, by: str, talk_of=lambda item: item, server: str = "") -> list[Group]:
    """Groups talks, or hits through `talk_of`; keeps their order inside each group."""
    found: dict[str, tuple[str, list]] = {}
    rest = []
    for item in items:
        names = {name.casefold(): name for name in _names(talk_of(item), by)}
        for key, name in names.items():
            found.setdefault(key, (name, []))[1].append(item)
        if not names:
            rest.append(item)
    # Years and events follow the talks (newest first), people and tags the alphabet.
    keys = sorted(found) if by in ("person", "schlagwort") else list(found)
    groups = []
    for key in keys:
        name, members = found[key]
        if by == "person":
            known = interactions.person(name).get("name", "")
            page = reverse("profile", args=[name])
            groups.append(Group(f"@{name}", page, members, account=name, known=known))
        elif by == "veranstaltung" and (event := talk_of(members[0]).occasion):
            speakers = (talk_of(member).status_base for member in members)
            url = hashtags.page_url(event.hashtag, server, *speakers)
            groups.append(Group(name, reverse("event", args=[event.pk]), members, event.hashtag, url))
        else:
            groups.append(Group(name, "", members))
    if rest:
        label = _("Ohne Veranstaltung") if by == "veranstaltung" else _("Ohne Schlagwort")
        groups.append(Group(label, "", rest, rest=True))
    return groups
