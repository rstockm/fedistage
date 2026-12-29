"""Turn an uploaded PDF, PPTX or ODP into slide images, link cards and slide texts.

Everything that decodes the foreign document runs in the sandbox. Pillow only reads the
PNG files rendered by poppler.
"""

import io
import logging
import os
import re
import stat
import tempfile
import time
import zipfile
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils.translation import gettext as _
from PIL import Image, ImageOps

from . import sandbox, storage
from .models import Slide, Version

log = logging.getLogger(__name__)

SLIDE_SIZE = 1600  # longest side, which also bounds the width
CARD_SIZE = (1200, 630)
CARD_BACKGROUND = (16, 18, 28)
MAX_PIXELS = SLIDE_SIZE * SLIDE_SIZE
MAX_IMAGE_BYTES = 30 * sandbox.MiB
MAX_TEXT_BYTES = 100 * 1024
CONVERT_TIMEOUT = 180
PAGE_TIMEOUT = 60
TOTAL_TIMEOUT = 900  # without the time spent on the store
STORE_RETRY_DELAYS = (2, 10, 30)  # seconds; nobody waits for the worker as for a web page
PDF_EXPORT = (
    "pdf:impress_pdf_Export:{"
    '"ExportHiddenSlides":{"type":"boolean","value":"false"},'
    '"ExportNotesPages":{"type":"boolean","value":"false"},'
    '"ExportNotes":{"type":"boolean","value":"false"}}'
)


class ImportFailed(Exception):
    """Carries a German message that is shown to the owner."""


def _damaged() -> ImportFailed:
    return ImportFailed(
        _("Die Datei konnte nicht gelesen werden. Ist sie beschädigt oder mit einem Passwort geschützt?")
    )


def _check_source(source: Path) -> str:
    """Return the suffix if size and content fit the file name."""
    size = source.stat().st_size
    if size > settings.MAX_UPLOAD_BYTES:
        limit = settings.MAX_UPLOAD_BYTES // sandbox.MiB
        raise ImportFailed(_("Die Datei ist größer als %(limit)d MB.") % {"limit": limit})
    suffix = source.suffix.lower()
    if suffix == ".pdf":
        with source.open("rb") as handle:
            valid = handle.read(5) == b"%PDF-"
    elif suffix in (".pptx", ".odp"):
        valid = _is_presentation(source, suffix)
    else:
        raise ImportFailed(_("Nur PDF-, PPTX- und ODP-Dateien können importiert werden."))
    if not valid:
        raise ImportFailed(_("Der Inhalt der Datei passt nicht zur Dateiendung oder ist beschädigt."))
    return suffix


def _is_presentation(source: Path, suffix: str) -> bool:
    try:
        with zipfile.ZipFile(source) as archive:
            names = set(archive.namelist())
            if suffix == ".pptx":
                return {"[Content_Types].xml", "ppt/presentation.xml"} <= names
            with archive.open("mimetype") as handle:
                return handle.read(100) == b"application/vnd.oasis.opendocument.presentation"
    except Exception:  # zipfile raises a wide range of errors on broken input
        return False


def _read_output(path: Path, limit: int) -> bytes:
    """Read a file written by the sandbox: no symlinks, regular files only, bounded."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as error:
        raise _damaged() from error
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise _damaged()
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise _damaged()
    return data


def _convert_to_pdf(work: Path, name: str) -> None:
    sandbox.run(
        [
            "/usr/bin/soffice",
            "--headless",
            "--norestore",
            "--nolockcheck",
            f"-env:UserInstallation=file://{sandbox.WORK}/profile",
            "--convert-to",
            PDF_EXPORT,
            "--outdir",
            sandbox.WORK,
            f"{sandbox.WORK}/{name}",
        ],
        work,
        timeout=CONVERT_TIMEOUT,
        cpu=CONVERT_TIMEOUT,
        memory=4096 * sandbox.MiB,
        file_size=500 * sandbox.MiB,
    )


def _page_count(work: Path) -> int:
    output = sandbox.run(["/usr/bin/pdfinfo", "source.pdf"], work, timeout=PAGE_TIMEOUT)
    # The last match: document metadata is printed before the real page count.
    matches = re.findall(r"^Pages:\s+(\d+)\s*$", output, re.MULTILINE)
    if not matches or int(matches[-1]) < 1:
        raise _damaged()
    pages = int(matches[-1])
    if pages > settings.MAX_SLIDES:
        raise ImportFailed(_("Der Vortrag hat mehr als %(limit)d Folien.") % {"limit": settings.MAX_SLIDES})
    return pages


def _render_page(work: Path, page: int) -> tuple[Image.Image, str]:
    select = ["-f", str(page), "-l", str(page)]
    sandbox.run(
        ["/usr/bin/pdftoppm", *select, "-singlefile", "-png", "-scale-to", str(SLIDE_SIZE),
         "source.pdf", "page"],
        work,
        timeout=PAGE_TIMEOUT,
    )  # fmt: skip
    sandbox.run(
        ["/usr/bin/pdftotext", *select, "-enc", "UTF-8", "source.pdf", "page.txt"],
        work,
        timeout=PAGE_TIMEOUT,
        file_size=MAX_TEXT_BYTES,
    )
    data = _read_output(work / "page.png", MAX_IMAGE_BYTES)
    text = _read_output(work / "page.txt", MAX_TEXT_BYTES).decode("utf-8", "replace")
    image = Image.open(io.BytesIO(data), formats=["PNG"])
    if image.width * image.height > MAX_PIXELS:
        raise _damaged()
    image = image.convert("RGB")
    (work / "page.png").unlink()
    (work / "page.txt").unlink()
    return image, text.replace("\0", "").strip()


def _link_card(image: Image.Image) -> Image.Image:
    fitted = ImageOps.contain(image, CARD_SIZE, Image.Resampling.LANCZOS)
    card = Image.new("RGB", CARD_SIZE, CARD_BACKGROUND)
    card.paste(fitted, ((CARD_SIZE[0] - fitted.width) // 2, (CARD_SIZE[1] - fitted.height) // 2))
    return card


def _png(image: Image.Image) -> bytes:
    output = io.BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def _patiently(action, *args) -> None:
    """Call a function of the store again after a short outage."""
    for delay in STORE_RETRY_DELAYS:
        try:
            return action(*args)
        except storage.StorageUnavailable:
            time.sleep(delay)
    return action(*args)


def _store_slide(version: Version, position: int, image: Image.Image) -> None:
    _patiently(storage.save, storage.image_name(version, position), _png(image))
    _patiently(storage.save, storage.card_name(version, position), _png(_link_card(image)))
    _patiently(storage.save, storage.thumb_name(version, position), storage.make_thumbnail(image))


def _extract(version: Version) -> list[str]:
    """Write images and cards of all slides and return their texts in order."""
    with tempfile.TemporaryDirectory(prefix="fedistage-import-", ignore_cleanup_errors=True) as directory:
        work = Path(directory)
        source = work / ("source" + Path(version.source_name).suffix.lower())
        try:
            _patiently(storage.fetch_source, version, source)
        except FileNotFoundError as error:
            raise ImportFailed(_("Die hochgeladene Datei wurde nicht gefunden.")) from error
        suffix = _check_source(source)
        sandbox.check(work)
        _patiently(storage.store_source, version)
        deadline = time.monotonic() + TOTAL_TIMEOUT
        if suffix != ".pdf":
            _convert_to_pdf(work, f"source{suffix}")
            if not (work / "source.pdf").is_file() or (work / "source.pdf").is_symlink():
                raise _damaged()
        texts = []
        total = _page_count(work)
        storage.write_progress(version, 0, total)
        for page in range(1, total + 1):
            if time.monotonic() > deadline:
                raise sandbox.SandboxTimeout("total")
            image, text = _render_page(work, page)
            started = time.monotonic()
            _store_slide(version, page, image)
            deadline += time.monotonic() - started
            storage.write_progress(version, page, total)
            texts.append(text)
    return texts


def process_version(version: Version) -> None:
    """Import the stored source file. Ends in state `ready` or `failed`."""
    unpublished = Version.objects.filter(pk=version.pk).exclude(state=Version.State.PUBLISHED)
    if not unpublished.exists():
        return
    try:
        texts = _extract(version)
        with transaction.atomic():
            Slide.objects.filter(version=version).delete()
            Slide.objects.bulk_create(
                Slide(version=version, position=position, text=text)
                for position, text in enumerate(texts, start=1)
            )
            unpublished.update(state=Version.State.READY, error="")
    except ImportFailed as error:
        _fail(version, str(error))
    except storage.StorageUnavailable:
        log.warning("Import of version %s stopped: store unavailable", version.pk)
        _fail(version, _("Der Dateispeicher ist zurzeit nicht erreichbar. Bitte später erneut hochladen."))
    except sandbox.SandboxUnavailable:
        log.exception("Sandbox unavailable, import of version %s rejected", version.pk)
        _fail(version, _("Der Import ist zurzeit nicht möglich: Die geschützte Verarbeitung fehlt."))
    except sandbox.SandboxTimeout:
        log.warning("Import of version %s timed out", version.pk)
        _fail(version, _("Die Verarbeitung hat zu lange gedauert und wurde abgebrochen."))
    except sandbox.SandboxError:
        log.warning("Import of version %s failed", version.pk, exc_info=True)
        _fail(version, str(_damaged()))
    except Exception:
        log.exception("Unexpected error while importing version %s", version.pk)
        _fail(version, _("Beim Import ist ein unerwarteter Fehler aufgetreten."))
    else:
        storage.finish_import(version)
    version.refresh_from_db(fields=["state", "error"])


def _fail(version: Version, message: str) -> None:
    # The state first: if the store is down, cleaning up fails too and must not repeat the import.
    failed = (
        Version.objects.filter(pk=version.pk)
        .exclude(state=Version.State.PUBLISHED)
        .update(state=Version.State.FAILED, error=message[:300])
    )
    if not failed:
        return
    Slide.objects.filter(version=version).delete()
    try:
        storage.remove_outputs(version)
    except storage.StorageUnavailable:
        log.warning("Files of failed version %s remain in the store", version.pk)
    storage.finish_import(version)


def run_pending() -> bool:
    """Claim and process the oldest queued version. False if none is waiting."""
    queued = Version.objects.filter(state=Version.State.QUEUED).order_by("created_at")
    while version := queued.first():
        claimed = Version.objects.filter(pk=version.pk, state=Version.State.QUEUED).update(
            state=Version.State.PROCESSING
        )
        if claimed:
            process_version(version)
            return True
    return False
