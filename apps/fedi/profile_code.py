"""Proof of an account without OAuth: a short-lived code in the public profile."""

import secrets
import time

from django.utils.translation import gettext as _

from . import http
from .conversation import html_to_text, safe_url
from .errors import FediError
from .oauth import Home

CODE_SECONDS = 1800
MAX_CHECKS = 20


def usable(pending: dict) -> bool:
    return time.time() - pending["created"] <= CODE_SECONDS and pending["checks"] < MAX_CHECKS


def start(home: Home) -> dict:
    """New code as JSON-serialisable data for the session. Fails early if the profile cannot be used."""
    profile = _profile(home.actor_url)
    # Some services repeat the typed spelling in WebFinger: the profile knows the real one.
    name, _sep, domain = home.acct.partition("@")
    spelled = profile.get("preferredUsername")
    if isinstance(spelled, str) and spelled.lower() == name.lower():
        name = spelled
    return {
        "base": home.base,
        "acct": f"{name}@{domain}",
        "actor_url": home.actor_url,
        "page": _page(profile, home.base) or home.actor_url,
        "code": "fedistage-" + secrets.token_hex(10),
        "created": time.time(),
        "checks": 0,
    }


def check(pending: dict) -> dict:
    """The identity (same format as with OAuth) if the profile contains the code.

    The caller counts the checks, asks `usable` first and drops `pending` after success (single use).
    """
    profile = _profile(pending["actor_url"])
    if pending["code"] not in _text(profile):
        raise FediError(
            _(
                "Der Code steht noch nicht in deinem Profil. "
                "Manche Dienste zeigen Änderungen erst nach Minuten."
            )
        )
    name = profile.get("name") or profile.get("preferredUsername") or pending["acct"].split("@")[0]
    identity = {
        "acct": pending["acct"],
        "url": _page(profile, pending["base"]) or pending["actor_url"],
        "base": pending["base"],
        "name": str(name)[:200],
    }
    avatar = next(filter(None, (safe_url(url) for url in _links(profile.get("icon"), "url"))), "")
    if avatar:
        identity["avatar"] = avatar
    return identity


def _profile(actor_url: str) -> dict:
    """The actor document, straight from the home service."""
    headers = {"Accept": "application/activity+json"}
    # Some services cache profiles for hours; an unknown parameter asks for a fresh copy.
    fresh = f"{actor_url}{'&' if '?' in actor_url else '?'}fedistage={secrets.token_hex(4)}"
    try:
        data = http.get_json(fresh, headers=headers)
    except FediError:
        try:
            data = http.get_json(actor_url, headers=headers)
        except FediError as exc:
            if exc.status in (401, 403, 404):
                raise FediError(
                    _("Dein Dienst zeigt dein Profil nicht öffentlich. Der Code lässt sich so nicht prüfen."),
                    status=exc.status,
                ) from None
            raise
    if not isinstance(data, dict) or data.get("id") != actor_url:
        raise FediError(_("Die Angaben der Server zu diesem Konto passen nicht zusammen."))
    if "Group" in _list(data.get("type")):
        raise FediError(
            _("Das ist ein Kanal oder eine Gruppe. Bitte gib dein persönliches Konto auf diesem Dienst an.")
        )
    return data


def _list(value) -> list:
    return value if isinstance(value, list) else [value]


def _links(value, key: str) -> list:
    """Addresses of a property that may be a string, a link object or a list of them."""
    return [item.get(key) if isinstance(item, dict) else item for item in _list(value)]


def _page(profile: dict, base: str) -> str:
    """The profile page for people, if it belongs to the home service."""
    for url in map(safe_url, _links(profile.get("url"), "href")):
        if url and http.origin(url) == base:
            return url
    return ""


def _text(profile: dict) -> str:
    """What the person wrote: description and profile fields."""
    fields = [field for field in _list(profile.get("attachment")) if isinstance(field, dict)]
    values = [profile.get("summary"), *(field.get("value") for field in fields)]
    return "\n".join(html_to_text(value) for value in values if isinstance(value, str))
