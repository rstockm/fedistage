"""Groups of the overview. A talk with several tags stands in each of its groups."""

from typing import NamedTuple

from django.urls import reverse
from django.utils.http import urlencode
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

DEFAULT = "jahr"
CHOICES = {
    "jahr": gettext_lazy("Jahre"),
    "person": gettext_lazy("Personen"),
    "veranstaltung": gettext_lazy("Veranstaltungen"),
    "schlagwort": gettext_lazy("Schlagworte"),
}


class Group(NamedTuple):
    label: str
    url: str  # profile of a person, otherwise empty
    talks: list


def chosen(params) -> str:
    value = params.get("gruppe", "")
    return value if value in CHOICES else DEFAULT


def choices(by: str, params: dict) -> list[dict]:
    """The switch: each address keeps search word and filters."""
    found = []
    for name, label in CHOICES.items():
        query = urlencode(params if name == DEFAULT else {**params, "gruppe": name})
        url = reverse("home") + (f"?{query}" if query else "")
        found.append({"name": name, "label": label, "url": url, "current": name == by})
    return found


def _names(talk, by: str) -> list[str]:
    if by == "jahr":
        return [talk.year]
    if by == "person":
        return [talk.owner.username]
    if by == "veranstaltung":
        return [talk.event] if talk.event else []
    return talk.tag_list


def group(talks, by: str) -> list[Group]:
    """Keeps the order of the talks inside each group."""
    found: dict[str, tuple[str, list]] = {}
    rest = []
    for talk in talks:
        names = {name.casefold(): name for name in _names(talk, by)}
        for key, name in names.items():
            found.setdefault(key, (name, []))[1].append(talk)
        if not names:
            rest.append(talk)
    # Years and events follow the talks (newest first), people and tags the alphabet.
    keys = sorted(found) if by in ("person", "schlagwort") else list(found)
    groups = []
    for key in keys:
        name, members = found[key]
        if by == "person":
            groups.append(Group(f"@{name}", reverse("profile", args=[name]), members))
        else:
            groups.append(Group(name, "", members))
    if rest:
        label = _("Ohne Veranstaltung") if by == "veranstaltung" else _("Ohne Schlagwort")
        groups.append(Group(label, "", rest))
    return groups
