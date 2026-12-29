"""Look up events in Wikidata.

Only the search text or item ID is sent, plus a User-Agent with our origin, which
Wikimedia requires as a contact. Everything that comes back is untrusted.
"""

import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlencode

from django.conf import settings
from django.utils.translation import gettext as _

from apps.fedi import http
from apps.fedi.conversation import safe_url
from apps.fedi.errors import FediError

API = "https://www.wikidata.org/w/api.php"
LIMIT = 6
TIMEOUT = 6.0
# Claims cannot be filtered by the API, and large items take hundreds of kilobytes.
MAX_BYTES = 8 * 1024 * 1024
_QID = re.compile(r"Q[1-9][0-9]{0,11}")
_TIME = re.compile(r"\+([0-9]{4})-([0-9]{2})-([0-9]{2})T")


@dataclass
class Candidate:
    id: str
    name: str
    description: str
    start: str  # "2025", "2025-03", "2025-03-25" or "", see apps/talks/dates.py
    end: str
    place: str
    website: str
    hashtag: str  # without "#"


def search(query: str, language: str = "de") -> list[Candidate]:
    """Full-text search, best match first. Items without any label are left out."""
    # 150 characters keep the encoded address within the limit of http.check_url.
    query = _text(query, 150)
    if not query:
        return []
    data = _call(action="query", generator="search", gsrsearch=query, gsrnamespace=0, gsrlimit=LIMIT)
    pages = _dict(_dict(data.get("query")).get("pages")).values()
    pages = sorted((_dict(page) for page in pages), key=_rank_in_search)
    ids = list(dict.fromkeys(page["title"] for page in pages if _is_qid(page.get("title"))))[:LIMIT]
    if not ids:
        return []
    entities = {entity.get("id"): entity for entity in _entities(ids) if _is_qid(entity.get("id"))}
    return _candidates([entities[qid] for qid in ids if qid in entities], language)


def get(qid: str, language: str = "de") -> Candidate | None:
    """One item by ID; None if the ID is invalid, unknown or without a label."""
    if not _is_qid(qid):
        return None
    # A merged item comes back under the ID it was merged into.
    entities = [entity for entity in _entities([qid]) if _is_qid(entity.get("id"))]
    found = _candidates(entities[:1], language)
    return found[0] if found else None


def _call(**params) -> dict:
    data = http.get_json(
        f"{API}?{urlencode({**params, 'format': 'json'})}",
        headers={"User-Agent": f"FediStage ({settings.PUBLIC_ORIGIN})"},
        timeout=TIMEOUT,
        max_bytes=MAX_BYTES,
    )
    if isinstance(data, dict):
        if "error" not in data:
            return data
        if _dict(data["error"]).get("code") == "no-such-entity":
            return {}
    raise FediError(_("Der Server hat keine gültige Antwort geliefert."))


def _entities(ids: list[str], props: str = "labels|descriptions|claims") -> list[dict]:
    # All languages, so that there is a label to fall back to.
    data = _call(action="wbgetentities", ids="|".join(ids), props=props)
    entities = (_dict(entity) for entity in _dict(data.get("entities")).values())
    return [entity for entity in entities if "missing" not in entity]


def _candidates(entities: list[dict], language: str) -> list[Candidate]:
    found, places = [], {}
    for entity in entities:
        name = _term(entity.get("labels"), language, 200)
        if not name:
            continue
        claims = _dict(entity.get("claims"))
        start = _first(claims, "P580", _date) or _first(claims, "P585", _date)
        candidate = Candidate(
            id=entity["id"],
            name=name,
            description=_term(entity.get("descriptions"), language, 300),
            start=start,
            end=_first(claims, "P582", _date),
            place="",
            website=_first(claims, "P856", _website),
            hashtag=_first(claims, "P2572", _hashtag),
        )
        found.append(candidate)
        place = _first(claims, "P276", _item)
        if place:
            places[candidate.id] = place
    if places:
        labels = {
            entity.get("id"): _term(entity.get("labels"), language, 200)
            for entity in _entities(list(dict.fromkeys(places.values())), props="labels")
            if _is_qid(entity.get("id"))
        }
        for candidate in found:
            candidate.place = labels.get(places.get(candidate.id), "")
    return found


def _first(claims: dict, prop: str, convert) -> str:
    """The first usable value among the statements of the best rank."""
    statements = [_dict(statement) for statement in _list(claims.get(prop))]
    best = [s for s in statements if s.get("rank") == "preferred"]
    best = best or [s for s in statements if s.get("rank") != "deprecated"]
    for statement in best:
        snak = _dict(statement.get("mainsnak"))
        if snak.get("snaktype") == "value":
            value = convert(_dict(snak.get("datavalue")).get("value"))
            if value:
                return value
    return ""


def _date(value) -> str:
    value = _dict(value)
    time, precision = value.get("time"), value.get("precision")
    match = _TIME.match(time) if isinstance(time, str) else None
    if not match or type(precision) is not int:
        return ""
    length = {9: 4, 10: 7}.get(precision, 10 if precision == 11 else 0)
    if not length:
        return ""
    year, month, day = (int(part) for part in match.groups())
    # Parts beyond the precision are often zero and do not count.
    try:
        full = date(year, month if length >= 7 else 1, day if length == 10 else 1)
    except ValueError:
        return ""
    return full.isoformat()[:length]


def _website(value) -> str:
    if not isinstance(value, str) or len(value) > 500 or not value.isprintable():
        return ""
    return safe_url(value) if value.lower().startswith("https://") else ""


def _hashtag(value) -> str:
    if not isinstance(value, str):
        return ""
    tag = value.removeprefix("#")
    if not re.fullmatch(r"\w{1,100}", tag) or re.fullmatch(r"[\d_]+", tag):
        return ""
    return tag


def _item(value) -> str:
    qid = _dict(value).get("id")
    return qid if _is_qid(qid) else ""


def _term(terms, language: str, limit: int) -> str:
    """A label or description in the best available language."""
    terms = _dict(terms)
    for code in dict.fromkeys([language, "de", "en", "mul", *terms]):
        text = _text(_dict(terms.get(code)).get("value"), limit)
        if text:
            return text
    return ""


def _text(value, limit: int) -> str:
    """One line of printable text, no longer than `limit`."""
    if not isinstance(value, str):
        return ""
    words = " ".join(value.split())
    return "".join(c for c in words if c.isprintable())[:limit].strip()


def _rank_in_search(page: dict) -> int:
    index = page.get("index")
    return index if type(index) is int else LIMIT + 1


def _is_qid(value) -> bool:
    return isinstance(value, str) and _QID.fullmatch(value) is not None


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []
