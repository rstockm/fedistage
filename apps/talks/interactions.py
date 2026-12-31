"""Numbers and speaker pictures for the selection window, collected by the worker (ADR-0019)."""

import json
import logging
import os
import time
from urllib.parse import urlencode

from django.conf import settings

from apps.fedi import conversation, http
from apps.fedi.errors import FediError

from .conversations import slide_pictures
from .models import Talk

REFRESH_SECONDS = 3600
PAUSE_SECONDS = 60  # between two looks when nothing is due
# Between two entries (up to 3 requests): stays well below the usual 300 requests in 5 minutes of a server.
SPACING_SECONDS = 5
_quiet_until = 0.0


def _path():
    return settings.STATE_DIR / "interactions.json"


def read() -> dict:
    """{"talks": {id: {"n", "status", "at"}}, "people": {acct: {"avatar", "at"}}}"""
    try:
        data = json.loads(_path().read_text())
        return {"talks": dict(data["talks"]), "people": dict(data["people"])}
    except (OSError, ValueError, KeyError, TypeError):
        return {"talks": {}, "people": {}}


def _write(data: dict) -> None:
    temporary = _path().with_suffix(".tmp")
    temporary.write_text(json.dumps(data))
    os.replace(temporary, _path())


def _count(talk) -> int | None:
    """Likes, boosts and comments of the announcement and the reactions to its slide pictures."""
    try:
        thread = conversation.load(talk.status_base, talk.status_id, brief=True)
    except FediError:
        return None
    pictures = slide_pictures(talk)
    total = (thread.root.favourites or 0) + (thread.root.boosts or 0)
    for reply in thread.replies:
        total += (reply.favourites or 0) + (reply.boosts or 0) if reply.uri in pictures else 1
    return total


def _avatar(acct: str, base: str) -> str | None:
    name, _, domain = acct.partition("@")
    url = f"{base or 'https://' + domain}/api/v1/accounts/lookup?{urlencode({'acct': name})}"
    try:
        account = http.get_json(url, timeout=conversation.COUNT_TIMEOUT)
    except FediError:
        return None
    return conversation.avatar_url(account) if isinstance(account, dict) else None


def refresh_one() -> bool:
    """Renew the oldest due entry. False if there is nothing to do for now."""
    global _quiet_until
    now = time.time()
    if now < _quiet_until:
        return False
    public = Talk.objects.filter(withdrawn_at=None, current__isnull=False)
    talks = list(public.select_related("owner").prefetch_related("speakers"))
    announced = {str(talk.pk): talk for talk in talks if talk.status_id}
    bases = {person.acct: "" for talk in talks for person in talk.co_speakers if person.acct}
    bases |= {talk.owner.username: "" for talk in talks}
    bases |= {talk.owner.username: talk.status_base for talk in announced.values()}
    data = read()
    kept = {
        "talks": {key: entry for key, entry in data["talks"].items() if key in announced},
        "people": {key: entry for key, entry in data["people"].items() if key in bases},
    }

    def age(kind, key):
        entry = kept[kind].get(key)
        if not entry or (kind == "talks" and entry["status"] != announced[key].status_id):
            return 0
        return entry["at"]

    due = [(age("talks", key), "talks", key) for key in announced]
    due += [(age("people", key), "people", key) for key in bases]
    at, kind, key = min(due, default=(now, "", ""))
    if at > now - REFRESH_SECONDS:
        if kept != data:
            _write(kept)  # forget deleted and withdrawn talks even if nothing is due
        _quiet_until = now + PAUSE_SECONDS
        return False
    old = kept[kind].get(key, {})
    status = announced[key].status_id if kind == "talks" else ""
    try:
        found = _count(announced[key]) if kind == "talks" else _avatar(key, bases[key])
    except Exception:  # one odd answer must neither stop the worker nor hold up the other entries
        logging.getLogger(__name__).exception("refreshing interactions failed")
        found = None
    # A failed request keeps the last value and waits for the next round like any other.
    if kind == "talks":
        last = old.get("n", 0) if old.get("status") == status else 0
        kept[kind][key] = {"n": last if found is None else found, "status": status, "at": now}
    else:
        kept[kind][key] = {"avatar": old.get("avatar", "") if found is None else found, "at": now}
    _write(kept)
    _quiet_until = now + SPACING_SECONDS
    return True
