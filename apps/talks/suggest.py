"""Suggest details of a talk from what its own file says.

The input is tool output about an untrusted document: plain text in, plain text out.
The presenter checks every value in the private preview.
"""

import html
import re
from pathlib import Path

from . import dates

TITLE_HEIGHT = 0.85  # lines at least this high compared to the highest belong to the title
TITLE_LINES = 4  # more lines of one size are running text, not a title

SUBTITLE_HEIGHT = 0.35  # smaller lines, compared to the title, are footnotes
SUBTITLE_LINES = 2
LINE_DISTANCE = 1.6  # from top to top, compared to the height, within one text

_LINE = re.compile(
    r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', re.S
)
_WORD = re.compile(r"<word [^>]*>([^<]*)</word>")

GERMAN = frozenset(
    "der die das und ist nicht mit für von ein eine einen auf zu den dem im wir auch sich wie oder "
    "werden wird sind bei aus".split()
)
ENGLISH = frozenset(
    "the and of to is are with for on this that we you it be not or from by how what can our your".split()
)

_MONTHS = {
    name: number
    for number, names in enumerate(
        (
            "januar january jan",
            "februar february feb",
            "märz march mär mar",
            "april apr",
            "mai may",
            "juni june jun",
            "juli july jul",
            "august aug",
            "september sept sep",
            "oktober october okt oct",
            "november nov",
            "dezember december dez dec",
        ),
        start=1,
    )
    for name in names.split()
}
_NAME = "(?P<month>" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\b\.?"
_YEAR = r"(?P<year>(?:19|20)\d\d)\b"
# Most precise first: what one pattern has read is not read again.
_DATES = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        rf"\b(?P<day>\d{{1,2}})\.\s?(?P<month>\d{{1,2}})\.\s?{_YEAR}",
        r"\b(?P<year>(?:19|20)\d\d)-(?P<month>\d\d)-(?P<day>\d\d)\b",
        rf"\b(?P<day>\d{{1,2}})(?:\.|st|nd|rd|th)?\s+{_NAME}\s+{_YEAR}",
        rf"\b{_NAME}\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?,?\s+{_YEAR}",
        rf"\b{_NAME}\s+{_YEAR}",
    )
]
# A day before the date on the same line, as in "12.–14. März"; not "38C3 – 27. Dezember".
_RANGE = re.compile(r"(?<!\w)\d{1,2}\.?[ \t]*(?:[-–—/]|bis|to)[ \t]*\Z")
# Dates without a year as well, account, mail and web addresses.
_NO_SUBTITLE = [
    *_DATES,
    re.compile(rf"\b\d{{1,2}}(?:\.|st|nd|rd|th)?\s+{_NAME}", re.IGNORECASE),
    re.compile(rf"\b{_NAME}\s+\d{{1,2}}\b", re.IGNORECASE),
    re.compile(r"\b\d{1,2}\.\s?\d{1,2}\.|\b\d{1,2}/\d{1,2}/\d{2}"),
    re.compile(r"@|://|\bwww\.|\w\.(?:de|org|net|com|eu|info|social)\b", re.IGNORECASE),
]
DATE_TEXT = 5000  # a title page is short; a longer one must not keep the database busy


def file_title(name: str) -> str:
    """Title of an upload before anything is known about its content."""
    return Path(name).stem.replace("-", " ").strip()[:200]


def _lines(layout: str) -> list[tuple[float, float, float, str]]:
    """Top, left, height and text of the lines of a page in reading order."""
    lines = []
    for match in _LINE.finditer(layout):
        left, top, right, bottom = (float(value) for value in match.groups()[:4])
        text = " ".join(html.unescape(word) for word in _WORD.findall(match[5]))
        # Vertical text would otherwise count as huge.
        if sum(c.isalpha() for c in text) >= 3 and bottom - top < right - left:
            lines.append((top, left, bottom - top, " ".join(text.split())))
    return sorted(lines)


def _largest(lines: list) -> list:
    highest = max((line[2] for line in lines), default=0)
    return [line for line in lines if line[2] >= highest * TITLE_HEIGHT]


def title(layout: str) -> str:
    """The largest type on the first page, from `pdftotext -bbox-layout`."""
    largest = _largest(_lines(layout))
    if len(largest) > TITLE_LINES:
        return ""
    return " ".join(line[3] for line in largest)[:200]


def subtitle(layout: str) -> str:
    """The largest type below the title, if it comes first there and is no date or address."""
    lines = _lines(layout)
    heading = _largest(lines)
    if not heading or len(heading) > TITLE_LINES:
        return ""
    below = [line for line in lines if line[0] > heading[-1][0] and line not in heading]
    leading = _largest(below)
    if not leading or len(leading) > SUBTITLE_LINES or leading != below[: len(leading)]:
        return ""
    if leading[0][2] < heading[0][2] * SUBTITLE_HEIGHT:
        return ""
    # A second line further down is something else, like the name of the speaker.
    if len(leading) == 2 and leading[1][0] - leading[0][0] > leading[0][2] * LINE_DISTANCE:
        leading.pop()
    # Cut first: the text is untrusted and may be long.
    text = " ".join(line[3] for line in leading)[:200].strip()
    return "" if any(pattern.search(text) for pattern in _NO_SUBTITLE) else text


def language(texts: list[str]) -> str:
    """`de` or `en` if the common words of one clearly win, otherwise empty."""
    words = re.findall(r"[^\W\d_]+", " ".join(texts).casefold())
    german = sum(word in GERMAN for word in words)
    english = sum(word in ENGLISH for word in words)
    if german >= 3 and german >= 2 * english:
        return "de"
    if english >= 3 and english >= 2 * german:
        return "en"
    return ""


def date(text: str) -> str:
    """The one date in the text with at least month and year, in the format of `dates`."""
    found = set()
    text = text[:DATE_TEXT]
    for pattern in _DATES:
        for match in pattern.finditer(text):
            parts = match.groupdict()
            month = parts["month"]
            # Case-insensitive matching also accepts letters like "İ" that are in no month name.
            month = month if month.isdigit() else str(_MONTHS.get(month.casefold(), ""))
            if not month:
                continue
            # Of a range of days only the month is certain.
            before = max(0, match.start() - 16)
            day = "" if _RANGE.search(text, before, match.start()) else parts.get("day") or ""
            try:
                found.add(dates.parse(parts["year"], month, day))
            except dates.InvalidDate:
                continue
        text = pattern.sub(lambda match: " " * len(match[0]), text)
    # "March 2025" beside "25 March 2025" says the same thing less precisely.
    precise = {value for value in found if not any(other.startswith(f"{value}-") for other in found)}
    return precise.pop() if len(precise) == 1 else ""


def _words(text: str) -> str:
    return f" {' '.join(re.findall(r'\w+', text.casefold()))} "


def event(text: str, known: list[str]) -> str:
    """The longest known event that the text names in whole words."""
    page = _words(text)
    named = [name for name in known if len(name) >= 4 and _words(name).strip() and _words(name) in page]
    return max(named, key=len, default="")


def keywords(info: str) -> tuple[str, str]:
    """Subject and keywords from the output of `pdfinfo`, as description and tags."""
    values = []
    for key in ("Subject", "Keywords"):
        match = re.search(rf"^{key}:[ \t]+(.*?)(?=^[A-Z][\w ]*:|\Z)", info, re.MULTILINE | re.DOTALL)
        values.append(match[1].replace("\0", "").strip() if match else "")
    description, tags = values
    return description, ", ".join(part.strip() for part in re.split(r"[,;\n]", tags) if part.strip())
