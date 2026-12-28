"""The signed-in account's picture and initials for the header.

The picture is passed through, so that the pages load nothing from foreign servers.
"""

import hashlib
import re

from django.http import Http404, HttpResponse
from django.views.decorators.http import require_GET

from apps.fedi import http
from apps.fedi.errors import FediError

MAX_AVATAR_BYTES = 2 * 1024 * 1024
SIGNATURES = ((b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"), (b"GIF8", "image/gif"))


def initials(identity: dict) -> str:
    """First letters of the first and last word of the name, else of the handle."""
    name = re.sub(r":\w+:", " ", identity.get("name") or "")  # custom emoji shortcodes
    words = [match[0] for word in name.split() if (match := re.search(r"[^\W_]", word))]
    letters = words[:1] + words[1:][-1:] or [identity["acct"][0]]
    return "".join(letter.upper()[0] for letter in letters)


def version(identity: dict) -> str:
    """Changes with the picture, so the browser cache never shows a stale one."""
    return hashlib.sha256(identity["avatar"].encode()).hexdigest()[:12]


def _content_type(data: bytes) -> str | None:
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return next((kind for signature, kind in SIGNATURES if data.startswith(signature)), None)


@require_GET
def avatar(request):
    """Only ever the own picture: the address comes from the session, never from the request."""
    url = (request.session.get("identity") or {}).get("avatar")
    if not url:
        raise Http404
    try:
        data = http.request(
            "GET", url, headers={"Accept": "image/*"}, timeout=5, max_bytes=MAX_AVATAR_BYTES, max_redirects=2
        ).body
    except FediError:
        raise Http404 from None
    kind = _content_type(data)
    if not kind:
        raise Http404
    response = HttpResponse(data, content_type=kind)
    response["Cache-Control"] = "private, max-age=86400"
    return response
