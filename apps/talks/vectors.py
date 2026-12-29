"""Slides as vector graphics next to the pictures, so that text stays sharp at any size.

They are optional: a slide without one is shown as PNG. Published talks get them on request
of their owner; requests are empty files in one directory, worked off by the import worker.
"""

import gzip
import logging
import re
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

from . import sandbox, storage
from .models import Version

log = logging.getLogger(__name__)

MAX_SVG_BYTES = 10 * sandbox.MiB
MAX_STORED_BYTES = 2 * sandbox.MiB  # compressed; larger ones page too slowly
TIMEOUT = 30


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
    if version is not None and not _upgrade(version) and requested(version):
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
    return True
