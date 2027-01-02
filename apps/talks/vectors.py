"""Slides as vector graphics next to the pictures, so that text stays sharp at any size.

They are optional: a slide without one is shown as PNG. Published talks get them on request
of their owner; requests are empty files in one directory, worked off by the import worker.
"""

import base64
import binascii
import functools
import gzip
import io
import logging
import re
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image

from . import sandbox, storage
from .models import Version

log = logging.getLogger(__name__)

MAX_SVG_BYTES = 10 * sandbox.MiB
MAX_STORED_BYTES = 2 * sandbox.MiB  # compressed; larger ones page too slowly
MAX_PAGE_PIXELS = 30_000_000  # packed per slide, which bounds the time
TIMEOUT = 30
PICTURE = re.compile(rb"data:image/(png|jpeg);base64,([A-Za-z0-9+/=\s]+)")
# With the attribute before it, if it has one: pdftocairo writes the size of the picture beside it.
EMBEDDED = re.compile(rb'(xlink:href=")?(' + PICTURE.pattern + rb")")


@functools.lru_cache(maxsize=4)
def _lighter(address: bytes) -> bytes:
    """An embedded PNG or heavy JPEG as WebP. The cache is for backgrounds that come back on every slide."""
    try:
        kind, body = PICTURE.fullmatch(address).groups()
        pack = storage.light if kind == b"png" else storage.light_jpeg
        picture = pack(base64.b64decode(body))
    except binascii.Error:
        return address
    return b"data:image/webp;base64," + base64.b64encode(picture) if picture else address


def forget_pictures() -> None:
    """After a talk: its backgrounds do not come back, and the worker runs for weeks."""
    _lighter.cache_clear()


def _pixels(address: bytes) -> int:
    """From the header of an embedded picture, without decoding it."""
    kind, body = PICTURE.fullmatch(address).groups()
    try:
        if kind == b"png":
            head = base64.b64decode(body[:32])
            return int.from_bytes(head[16:20]) * int.from_bytes(head[20:24])
        jpeg = base64.b64decode(body)
        if len(jpeg) <= storage.HEAVY_JPEG:  # stays, so it costs nothing
            return 0
        with Image.open(io.BytesIO(jpeg), formats=["JPEG"]) as image:
            return image.width * image.height if image.mode == "RGB" else 0
    except (binascii.Error, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return 0


def _lighten(data: bytes) -> bytes:
    """The vector graphic with its pictures as WebP, as far as the limit for one slide allows."""
    left = MAX_PAGE_PIXELS

    def replace(match):
        nonlocal left
        attribute, address = match[1] or b"", match[2]
        left -= _pixels(address)
        new = _lighter(address) if left >= 0 else address
        if attribute and new != address:  # a smaller picture must still fill its place exactly
            attribute = b'preserveAspectRatio="none" ' + attribute
        return attribute + new

    return EMBEDDED.sub(replace, data)


def make(work: Path, page: int) -> bytes | None:
    """The page of work/source.pdf as compressed SVG, or None if the picture has to do."""
    target = work / "page.svg"
    try:
        sandbox.run(
            ["/usr/bin/pdftocairo", "-svg", "-f", str(page), "-l", str(page), "source.pdf", "page.svg"],
            work,
            timeout=TIMEOUT,
            cpu=TIMEOUT,
            file_size=MAX_SVG_BYTES,
        )
        data = storage.read_output(target, MAX_SVG_BYTES)
    except (sandbox.SandboxError, OSError, ValueError):
        log.info("No vector graphic for page %d", page)
        return None
    finally:
        target.unlink(missing_ok=True)
    # Paper is white: without a background the page would show the dark interface.
    data, found = re.subn(
        rb"<svg\b[^>]*>", rb'\g<0><rect width="100%" height="100%" fill="#fff"/>', data, count=1
    )
    # At the size limit pdftocairo may stop writing and still report success.
    if not found or not data.rstrip().endswith(b"</svg>"):
        return None
    data = _lighten(data)
    packed = gzip.compress(data, mtime=0)
    return packed if len(packed) <= MAX_STORED_BYTES else None


def exist(version) -> bool:
    return any(storage.version_dir(version).glob("slide-*.svgz"))


def positions(version) -> set[int]:
    """Slides that have a vector graphic."""
    return {int(path.stem[6:]) for path in storage.version_dir(version).glob("slide-*.svgz")}


def _requests() -> Path:
    return settings.FILES_DIR / "vector-requests"


def _failed(version) -> Path:
    return storage.version_dir(version) / "vector-failed"


def _light(version) -> Path:
    """Says that the vector graphics were made with small pictures inside."""
    return storage.version_dir(version) / "vector-light-2"


def mark_light(version) -> None:
    try:
        _light(version).touch()
    except OSError:
        log.warning("Files of version %s are missing", version.pk)


def request_light() -> int:
    """Have older vector graphics made again, once. Talks shown as pictures only stay so."""
    published = Version.objects.filter(state=Version.State.PUBLISHED, talk__withdrawn_at__isnull=True)
    count = 0
    for version in published:
        if not exist(version) or _light(version).exists():
            continue
        try:
            request(version)
        except OSError:  # must not keep the worker from starting
            log.warning("Cannot request lighter slides for version %s", version.pk)
            continue
        count += 1
    return count


def requested(version) -> bool:
    return (_requests() / str(version.pk)).exists()


def failed(version) -> bool:
    return _failed(version).exists()


def request(version) -> None:
    _failed(version).unlink(missing_ok=True)
    _requests().mkdir(mode=0o700, parents=True, exist_ok=True)
    (_requests() / str(version.pk)).touch()


def remove(version) -> None:
    """Show pictures only. Also stops a request that is waiting or being worked on."""
    (_requests() / str(version.pk)).unlink(missing_ok=True)
    _failed(version).unlink(missing_ok=True)
    for path in storage.version_dir(version).glob("slide-*.svgz"):
        path.unlink(missing_ok=True)


def _next_request() -> Path | None:
    found = []
    for path in _requests().glob("*"):
        try:
            found.append((path.stat().st_mtime, path))
        except FileNotFoundError:  # withdrawn by the owner this moment
            continue
    return min(found)[1] if found else None


def run_pending() -> bool:
    """Work off the oldest request. False if none is waiting. Must not raise: it runs in the worker."""
    waiting = _next_request()
    if waiting is None:
        return False
    try:
        version = Version.objects.filter(pk=waiting.name, talk__withdrawn_at__isnull=True).first()
    except ValidationError:  # not one of our files
        version = None
    if version is not None:
        replacing = exist(version)
        # If it fails the earlier ones stay, without a new try at every start.
        if _upgrade(version) or replacing:
            if exist(version):
                mark_light(version)
        elif requested(version):
            remove(version)
            try:
                _failed(version).touch()
            except OSError:
                log.warning("Files of version %s are missing", version.pk)
    waiting.unlink(missing_ok=True)
    return True


def _upgrade(version) -> bool:
    from . import importer  # it uses this module, too

    deadline = time.monotonic() + importer.TOTAL_TIMEOUT
    try:
        # Results stay out of `work`: the tools can write there and could plant links.
        with (
            tempfile.TemporaryDirectory(prefix="fedistage-vector-", ignore_cleanup_errors=True) as directory,
            tempfile.TemporaryDirectory(prefix="fedistage-made-") as results,
        ):
            work = Path(directory)
            total = importer.open_pdf(version, work)[0]
            if total != version.slides.count():
                raise ValueError("other number of pages")
            made = {}
            for page in range(1, total + 1):
                if time.monotonic() > deadline:
                    raise sandbox.SandboxTimeout("total")
                if data := make(work, page):
                    made[page] = Path(results) / str(page)
                    made[page].write_bytes(data)
            if not made:
                raise ValueError("no page worked")
            for page, path in made.items():
                if not requested(version):
                    break
                storage.write(storage.vector_path(version, page), path.read_bytes())
        if not requested(version):  # the owner changed their mind meanwhile
            remove(version)
    except Exception as error:  # the message could quote the document
        log.warning("No vector graphics for version %s: %s", version.pk, type(error).__name__)
        return False
    finally:
        forget_pictures()
    return True
