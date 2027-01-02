"""Previews of videos offered for a whole talk: recognised by their address, described by the platform.

The worker asks the platform once and keeps title and preview picture here, so that reading a page
loads nothing from elsewhere; the platform's player is only loaded when somebody starts the video.
"""

import hashlib
import json
import logging
import os
import re
import time
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

from django.conf import settings

from apps.fedi import http
from apps.fedi.errors import FediError

from .models import MaterialOffer

RETRY_SECONDS = 3600
PICTURE_BYTES = 3 * 1024 * 1024
PICTURE_TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


@dataclass(frozen=True)
class Source:
    platform: str
    embed: str  # address of the platform's player
    describe: str  # address that answers with title and preview picture

    @property
    def origin(self) -> str:
        parts = urlsplit(self.embed)
        return f"{parts.scheme}://{parts.netloc}"


def _seconds(value: str) -> int:
    """Start time as platforms write it: "763", "763s" or "12m43s"; 0 if it is none."""
    found = re.fullmatch(r"(?:(\d{1,3})h)?(?:(\d{1,4})m)?(?:(\d{1,6})s?)?", value)
    if not found or not value:
        return 0
    hours, minutes, seconds = (int(part or 0) for part in found.groups())
    return hours * 3600 + minutes * 60 + seconds


def recognize(link: str) -> Source | None:
    """The video behind a link, judged by the address alone."""
    try:
        parts = urlsplit(link)
        port = parts.port
    except ValueError:
        return None
    host = parts.hostname or ""
    # The host ends up in the Content-Security-Policy: nothing but a plain name.
    if parts.scheme != "https" or not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host):
        return None
    query = parse_qs(parts.query)
    times = parse_qs(parts.fragment) | query  # Vimeo and media.ccc.de share "#t=763"
    start = _seconds((times.get("start") or times.get("t") or [""])[0])
    path = parts.path.rstrip("/")
    short = host.removeprefix("www.").removeprefix("m.")

    if short in ("youtube.com", "youtu.be"):
        if short == "youtu.be":
            key = path.lstrip("/")
        elif path == "/watch":
            key = query.get("v", [""])[0]
        else:
            key = re.sub(r"^/(live|shorts|embed)/", "", path)
        if not re.fullmatch(r"[\w-]{11}", key, re.ASCII):
            return None
        return Source(
            "YouTube",
            f"https://www.youtube-nocookie.com/embed/{key}?autoplay=1" + (f"&start={start}" if start else ""),
            "https://www.youtube.com/oembed?"
            + urlencode({"url": f"https://www.youtube.com/watch?v={key}", "format": "json"}),
        )
    if short == "vimeo.com" and (found := re.fullmatch(r"/(\d+)", path)):
        return Source(
            "Vimeo",
            f"https://player.vimeo.com/video/{found[1]}?autoplay=1" + (f"#t={start}s" if start else ""),
            "https://vimeo.com/api/oembed.json?" + urlencode({"url": f"https://vimeo.com/{found[1]}"}),
        )
    if host == "media.ccc.de" and (found := re.fullmatch(r"/v/([\w.-]+)", path, re.ASCII)):
        return Source(
            "media.ccc.de",
            f"https://media.ccc.de/v/{found[1]}/oembed" + (f"#t={start}" if start else ""),
            f"https://api.media.ccc.de/public/events/{found[1]}",
        )
    # PeerTube runs on any host: only its answer tells whether the address is one of its videos.
    uuid = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
    if found := re.fullmatch(rf"/(?:w|videos/watch)/({uuid}|[1-9A-HJ-NP-Za-km-z]{{22}})", path):
        origin = f"https://{host}" + (f":{port}" if port else "")
        return Source(
            "PeerTube",
            f"{origin}/videos/embed/{found[1]}?autoplay=1" + (f"&start={start}" if start else ""),
            f"{origin}/services/oembed?" + urlencode({"url": f"{origin}/w/{found[1]}"}),
        )
    return None


def _folder():
    return settings.STATE_DIR / "videos"


def _key(link: str) -> str:
    return hashlib.sha256(link.encode()).hexdigest()


def read(link: str) -> dict:
    """{"title", "picture", "at"}; without "picture" the platform did not answer as hoped."""
    try:
        return dict(json.loads((_folder() / f"{_key(link)}.json").read_text()))
    except (OSError, ValueError, TypeError):
        return {}


def picture(link: str):
    """Path and content type of the kept preview picture, or None."""
    name = read(link).get("picture")
    if not name:
        return None
    path = _folder() / name
    return (path, PICTURE_TYPES[path.suffix[1:]]) if path.is_file() else None


def preview(offer) -> dict | None:
    """What the player shows for an offer, once the worker has asked the platform."""
    source = recognize(offer.link)
    found = read(offer.link) if source else {}
    if not found.get("picture"):
        return None
    return {"offer": offer, "source": source, "title": found.get("title", "")}


def _suffix(data: bytes) -> str:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return "webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else ""


def _fetch(link: str, source: Source) -> dict:
    answer = http.get_json(source.describe, timeout=10)
    if not isinstance(answer, dict):
        return {}
    address = answer.get("thumbnail_url") or answer.get("thumb_url") or answer.get("poster_url")
    if not isinstance(address, str) or not address:
        return {}
    data = http.request("GET", urljoin(source.describe, address), timeout=10, max_bytes=PICTURE_BYTES).body
    suffix = _suffix(data)
    if not suffix:
        return {}
    name = f"{_key(link)}.{suffix}"
    (_folder() / name).write_bytes(data)
    # A lone surrogate in a foreign title must not break the page.
    title = str(answer.get("title") or "")[:300].encode("utf-8", "ignore").decode()
    return {"title": title, "picture": name}


def refresh_one() -> bool:
    """Ask about one video that is still unknown. False if there is none."""
    offers = MaterialOffer.objects.filter(
        state=MaterialOffer.State.ACCEPTED, slide=None, talk__withdrawn_at=None
    )
    wanted = {_key(link): link for link in offers.values_list("link", flat=True) if recognize(link)}
    folder = _folder()
    folder.mkdir(exist_ok=True)
    for path in folder.iterdir():
        if path.name.split(".")[0] not in wanted:
            path.unlink(missing_ok=True)  # the offer or its talk is gone
    for key, link in wanted.items():
        known = read(link)
        if known.get("picture") or known.get("at", 0) > time.time() - RETRY_SECONDS:
            continue
        try:
            found = _fetch(link, recognize(link))
        except FediError:
            found = {}
        except Exception:  # one odd answer must not stop the worker
            logging.getLogger(__name__).exception("fetching a video preview failed")
            found = {}
        temporary = folder / f"{key}.tmp"
        temporary.write_text(json.dumps(found | {"at": time.time()}))
        os.replace(temporary, folder / f"{key}.json")
        return True
    return False
