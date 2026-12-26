"""Actions on the acting person's home server (Mastodon-compatible API)."""

import mimetypes
import time
from pathlib import Path
from urllib.parse import urlencode

from django.utils.translation import gettext as _

from . import http
from .conversation import STATUS_ID, Post, account_domain, parse_status
from .errors import FediError

MEDIA_WAIT_SECONDS = 30


def _url(base: str, path: str) -> str:
    return http.origin(base) + path


def _id(value) -> str:
    value = str(value)
    if not STATUS_ID.fullmatch(value):
        raise FediError(_("Unbekannte Beitragskennung."))
    return value


def resolve(base: str, token: str, uri: str) -> str:
    """Local ID of a (possibly remote) post on the home server."""
    query = urlencode({"q": uri, "type": "statuses", "resolve": "true", "limit": 5})
    data = http.get_json(_url(base, "/api/v2/search?" + query), token=token)
    try:
        for status in data["statuses"]:
            if status["uri"] == uri:
                return _id(status["id"])
    except (KeyError, TypeError):
        pass
    raise FediError(_("Dein Server konnte diesen Beitrag nicht finden."))


def favourite(base: str, token: str, id: str, on: bool) -> None:
    action = "favourite" if on else "unfavourite"
    http.request("POST", _url(base, f"/api/v1/statuses/{_id(id)}/{action}"), token=token)


def boost(base: str, token: str, id: str, on: bool) -> None:
    action = "reblog" if on else "unreblog"
    http.request("POST", _url(base, f"/api/v1/statuses/{_id(id)}/{action}"), token=token)


def post(
    base: str,
    token: str,
    text: str,
    *,
    reply_to: str | None = None,
    media_ids=(),
    language: str | None = None,
    idempotency_key: str | None = None,
) -> Post:
    form = {
        "status": text,
        "visibility": "public",
        "in_reply_to_id": _id(reply_to) if reply_to else None,
        "media_ids": [_id(m) for m in media_ids],
        "language": language,
    }
    headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
    base = http.origin(base)
    data = http.request("POST", base + "/api/v1/statuses", token=token, form=form, headers=headers).json()
    result = parse_status(data, account_domain(base))
    if result is None:
        raise FediError(_("Der Server hat den Beitrag nicht bestätigt."))
    return result


def upload_image(base: str, token: str, path, description: str) -> str:
    path = Path(path)
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    suffix = mimetypes.guess_extension(content_type) or ""
    try:
        content = path.read_bytes()
    except OSError:
        raise FediError(_("Das Bild konnte nicht gelesen werden.")) from None
    response = http.request(
        "POST",
        _url(base, "/api/v2/media"),
        token=token,
        form={"description": description},
        files={"file": ("slide" + suffix, content_type, content)},
        timeout=60,
    )
    data = response.json()
    try:
        media_id = _id(data["id"])
    except (KeyError, TypeError):
        raise FediError(_("Der Server hat das Bild nicht angenommen.")) from None
    # 202: still processing; posting is only possible once the media endpoint answers 200.
    status = response.status
    deadline = time.monotonic() + MEDIA_WAIT_SECONDS
    while status in (202, 206):
        if time.monotonic() > deadline:
            raise FediError(_("Der Server verarbeitet das Bild noch. Bitte später erneut versuchen."))
        time.sleep(1)
        status = http.request("GET", _url(base, f"/api/v1/media/{media_id}"), token=token).status
    return media_id
