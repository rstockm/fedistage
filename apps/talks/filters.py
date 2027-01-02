"""Filters of the overview. Choices come only from the published talks handed in."""

from django.db.models import Exists, OuterRef, Value
from django.db.models.functions import Concat
from django.utils.translation import gettext as _

from . import interactions
from .access import given_by
from .models import MaterialOffer, Speaker

LANGUAGES = {"de": "Deutsch", "en": "English"}


class Filters:
    """Reads the address, offers the choices and narrows down the talks."""

    def __init__(self, params, talks):
        rows = list(talks.values_list("year", "owner__username", "event", "tags", "current__language"))
        years = sorted({row[0] for row in rows}, reverse=True)
        tags = {tag.casefold(): tag for row in rows for tag in row[3].split(", ") if tag}
        linked = Speaker.objects.filter(talk__in=talks.values("pk"), state__in=Speaker.PUBLIC)
        people = {row[1] for row in rows} | set(linked.exclude(acct="").values_list("acct", flat=True))
        languages = sorted({row[4] for row in rows})
        choices = [
            ("von", _("Von Jahr"), years),
            ("bis", _("Bis Jahr"), years),
            ("person", _("Person"), sorted(people)),
            ("veranstaltung", _("Veranstaltung"), sorted({row[2] for row in rows if row[2]})),
            ("schlagwort", _("Schlagwort"), [tags[key] for key in sorted(tags)]),
            ("sprache", _("Sprache der Folien"), languages),
        ]
        self.values = {}
        self.selects = []
        for name, label, options in choices:
            wanted = params.get(name, "").casefold()
            value = next((option for option in options if option.casefold() == wanted), "")
            if value:
                self.values[name] = value
            # One choice distinguishes nothing, unless some talks have no value at all.
            optional = name in ("veranstaltung", "schlagwort")
            if value or len(options) > (0 if optional else 1):
                pairs = [(option, LANGUAGES.get(option, option)) for option in options]
                if name == "person":
                    pairs = [(acct, _with_name(acct)) for acct in options]
                self.selects.append({"name": name, "label": label, "value": value, "options": pairs})

        self.checks = []
        for name, label, found in (
            ("gespraech", _("Mit Gespräch im Fediverse"), talks.exclude(status_id="")),
            ("material", _("Mit Material"), talks.filter(_has_material())),
        ):
            value = params.get(name) == "1"
            if value:
                self.values[name] = "1"
            if value or found.exists():
                self.checks.append({"name": name, "label": label, "checked": value})

        self.open = bool(self.values) or params.get("filter") == "1"

    def __len__(self):
        return len(self.values)

    def __bool__(self):
        return True

    def apply(self, talks):
        chosen = self.values
        if "von" in chosen and "bis" in chosen:
            first, last = sorted((chosen["von"], chosen["bis"]))
        else:
            first, last = chosen.get("von"), chosen.get("bis")
        if first:
            talks = talks.filter(year__gte=first)
        if last:
            talks = talks.filter(year__lte=last)
        if "person" in chosen:
            talks = talks.filter(given_by(chosen["person"]))
        if "veranstaltung" in chosen:
            talks = talks.filter(event=chosen["veranstaltung"])
        if "schlagwort" in chosen:
            talks = talks.annotate(all_tags=Concat(Value(", "), "tags", Value(", ")))
            talks = talks.filter(all_tags__icontains=f", {chosen['schlagwort']}, ")
        if "sprache" in chosen:
            talks = talks.filter(current__language=chosen["sprache"])
        if "gespraech" in chosen:
            talks = talks.exclude(status_id="")
        if "material" in chosen:
            talks = talks.filter(_has_material())
        return talks


def _with_name(acct: str) -> str:
    name = interactions.person(acct).get("name")
    return f"@{acct} · {name}" if name else f"@{acct}"


def _has_material():
    # A subquery: a join would multiply the counted slides.
    return Exists(MaterialOffer.objects.filter(talk=OuterRef("pk"), state=MaterialOffer.State.ACCEPTED))
