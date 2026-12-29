"""Dates of talks, as precise as they are known: `2009`, `2009-03` or `2009-03-25`.

The length of the text is the precision, and its order is the order in time.
"""

from datetime import date, timedelta
from typing import NamedTuple

from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

FIRST_YEAR = 1900


class InvalidDate(ValueError):
    """Carries a German message that is shown to the owner."""


class Shown(NamedTuple):
    iso: str
    text: str
    uploaded: bool  # not the day of the talk, only of its upload


def _number(text: str) -> int | None:
    text = text.strip()
    if not text:
        return None
    if not (text.isascii() and text.isdecimal() and len(text) <= 4):
        raise InvalidDate(_("Bitte Tag, Monat und Jahr als Zahlen angeben."))
    return int(text)


def parse(year: str = "", month: str = "", day: str = "") -> str:
    """Check the three form fields and return the stored text; empty if nothing is entered."""
    y, m, d = _number(year), _number(month), _number(day)
    if d is not None and m is None:
        raise InvalidDate(_("Zum Tag fehlt der Monat."))
    if m is not None and y is None:
        raise InvalidDate(_("Zum Monat fehlt das Jahr."))
    if y is None:
        return ""
    latest = timezone.localdate() + timedelta(days=365)
    if not FIRST_YEAR <= y <= latest.year:
        raise InvalidDate(_out_of_range())
    try:
        full = date(y, 1 if m is None else m, 1 if d is None else d).isoformat()
    except ValueError as error:
        raise InvalidDate(_("Dieses Datum gibt es nicht.")) from error
    value = full[: 4 if m is None else 7 if d is None else 10]
    if value > latest.isoformat()[: len(value)]:
        raise InvalidDate(_out_of_range())
    return value


def _out_of_range() -> str:
    return _("Das Datum muss zwischen 1900 und höchstens einem Jahr in der Zukunft liegen.")


def fields(value: str) -> dict[str, str]:
    """Split the stored text for the form, without leading zeros."""
    year, month, day = (value.split("-") + ["", ""])[:3]
    return {"year": year, "month": month.lstrip("0"), "day": day.lstrip("0")}


def label(value: str) -> str:
    """Write the date out in the language of the page, without inventing a month or day."""
    if len(value) == 4:
        return value
    if len(value) == 7:
        return date_format(date.fromisoformat(f"{value}-01"), "YEAR_MONTH_FORMAT")
    return date_format(date.fromisoformat(value), "DATE_FORMAT")
