"""Turn an uploaded PDF, PPTX, ODP or Keynote file into slide images, link cards and slide texts.

Everything that decodes the foreign document runs in the sandbox. Pillow only reads the
PNG files rendered by poppler.
"""

import io
import logging
import os
import re
import shutil
import sys
import sysconfig
import tempfile
import time
import zipfile
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils.translation import gettext as _
from PIL import Image, ImageOps

from . import publishing, sandbox, storage, suggest, vectors
from .access import known_talks
from .models import Origin, Slide, Talk, Version

log = logging.getLogger(__name__)

SLIDE_SIZE = 1600  # longest side, which also bounds the width
CARD_SIZE = (1200, 630)
CARD_BACKGROUND = (16, 18, 28)
MAX_PIXELS = SLIDE_SIZE * SLIDE_SIZE
MAX_IMAGE_BYTES = 30 * sandbox.MiB
MAX_TEXT_BYTES = 100 * 1024
MAX_LAYOUT_BYTES = 1024 * 1024
CONVERT_TIMEOUT = 180
KEYNOTE_SCRIPT = Path(__file__).with_name("keynote.py")
PAGE_TIMEOUT = 60
TOTAL_TIMEOUT = 900
PDF_EXPORT = (
    "pdf:impress_pdf_Export:{"
    '"ExportHiddenSlides":{"type":"boolean","value":"false"},'
    '"ExportNotesPages":{"type":"boolean","value":"false"},'
    '"ExportNotes":{"type":"boolean","value":"false"}}'
)


class ImportCancelled(Exception):
    """The owner discarded the version while it was being processed."""


class ImportFailed(Exception):
    """Carries a German message that is shown to the owner."""


def _damaged() -> ImportFailed:
    return ImportFailed(
        _("Die Datei konnte nicht gelesen werden. Ist sie beschädigt oder mit einem Passwort geschützt?")
    )


def _check_source(source: Path) -> str:
    """Return the suffix if size and content fit the file name."""
    try:
        size = source.stat().st_size
    except OSError as error:
        raise ImportFailed(_("Die hochgeladene Datei wurde nicht gefunden.")) from error
    if size > settings.MAX_UPLOAD_BYTES:
        limit = settings.MAX_UPLOAD_BYTES // sandbox.MiB
        raise ImportFailed(_("Die Datei ist größer als %(limit)d MB.") % {"limit": limit})
    suffix = source.suffix.lower()
    if suffix == ".pdf":
        with source.open("rb") as handle:
            valid = handle.read(5) == b"%PDF-"
    elif suffix in (".pptx", ".odp", ".key"):
        valid = _is_presentation(source, suffix)
    else:
        raise ImportFailed(_("Nur PDF-, PPTX-, ODP- und Keynote-Dateien können importiert werden."))
    if not valid:
        raise ImportFailed(_("Der Inhalt der Datei passt nicht zur Dateiendung oder ist beschädigt."))
    return suffix


def _is_presentation(source: Path, suffix: str) -> bool:
    try:
        with zipfile.ZipFile(source) as archive:
            names = set(archive.namelist())
            if suffix == ".key":
                # Old and package formats lack the index; keynote.py tells them apart.
                return any(name.startswith(("Index", "index.apxl")) for name in names)
            if suffix == ".pptx":
                return {"[Content_Types].xml", "ppt/presentation.xml"} <= names
            with archive.open("mimetype") as handle:
                return handle.read(100) == b"application/vnd.oasis.opendocument.presentation"
    except Exception:  # zipfile raises a wide range of errors on broken input
        return False


def _read_output(path: Path, limit: int) -> bytes:
    try:
        return storage.read_output(path, limit)
    except (OSError, ValueError) as error:
        raise _damaged() from error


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


def _prepare_keynote(work: Path) -> int:
    """Rewrite source.key so that hidden content is gone; return the number of slides."""
    shutil.copyfile(KEYNOTE_SCRIPT, work / "keynote.py")
    (work / "source.key").rename(work / "upload.key")
    # The app's interpreter and libraries (Pillow) are program code, readable in the sandbox.
    python = os.path.realpath(sys.executable)
    packages = sysconfig.get_path("purelib")
    code = tuple(path for path in (sys.base_prefix, packages) if not path.startswith("/usr/"))
    output = sandbox.run(
        [python, "-I", "-S", f"{sandbox.WORK}/keynote.py",
         f"{sandbox.WORK}/upload.key", f"{sandbox.WORK}/source.key", packages],
        work,
        timeout=CONVERT_TIMEOUT,
        cpu=CONVERT_TIMEOUT,
        memory=2048 * sandbox.MiB,
        file_size=300 * sandbox.MiB,
        read=code,
    ).split()  # fmt: skip
    if output == ["old"]:
        raise ImportFailed(
            _(
                "Dieses Keynote-Format wird nicht unterstützt. Speichere die Datei mit einem aktuellen "
                "Keynote neu oder lade einen PDF-Export hoch."
            )
        )
    if output == ["unclear"]:
        raise _keynote_unclear()
    if len(output) != 2 or output[0] != "ok" or not output[1].isdigit() or int(output[1]) < 1:
        raise _damaged()
    return int(output[1])


def _keynote_unclear() -> ImportFailed:
    return ImportFailed(
        _(
            "Aus dieser Keynote-Datei lässt sich nicht sicher erkennen, welche Folien sichtbar sind. "
            "Bitte exportiere sie in Keynote als PDF und lade das PDF hoch."
        )
    )


def _page_count(output: str) -> int:
    """Number of pages in the output of `pdfinfo`."""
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
        ["/usr/bin/pdftoppm", *select, "-singlefile", "-png", "-cropbox", "-scale-to", str(SLIDE_SIZE),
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


def _titles_of_first_page(work: Path) -> tuple[str, str]:
    """Title and subtitle. Never fails the import: without a usable answer there is just no suggestion."""
    try:
        sandbox.run(
            ["/usr/bin/pdftotext", "-f", "1", "-l", "1", "-bbox-layout", "source.pdf", "first.html"],
            work,
            timeout=PAGE_TIMEOUT,
            file_size=MAX_LAYOUT_BYTES,
        )
        layout = _read_output(work / "first.html", MAX_LAYOUT_BYTES).decode("utf-8", "replace")
        return suggest.title(layout), suggest.subtitle(layout)
    except Exception:  # no content in the log
        log.warning("No title suggestion", exc_info=False)
        return "", ""


def _check_wanted(version: Version) -> None:
    if not Version.objects.filter(pk=version.pk).exists():
        raise ImportCancelled


def open_pdf(version: Version, work: Path) -> tuple[int, str]:
    """Put the stored file as source.pdf into `work`; return its page count and `pdfinfo` output."""
    source = storage.source_path(version)
    suffix = _check_source(source)
    sandbox.check(work)
    shutil.copyfile(source, work / f"source{suffix}")
    presented = _prepare_keynote(work) if suffix == ".key" else None
    if suffix != ".pdf":
        _convert_to_pdf(work, f"source{suffix}")
        _check_wanted(version)
        if not (work / "source.pdf").is_file() or (work / "source.pdf").is_symlink():
            raise _damaged()
    info = sandbox.run(["/usr/bin/pdfinfo", "source.pdf"], work, timeout=PAGE_TIMEOUT)
    total = _page_count(info)
    if presented not in (None, total):
        raise _keynote_unclear()
    return total, info


def _extract(version: Version) -> tuple[list[str], str, tuple[str, str]]:
    """Write images, vector graphics and cards of all slides.

    Returns their texts in order, the output of `pdfinfo` and title and subtitle on the first page.
    """
    deadline = time.monotonic() + TOTAL_TIMEOUT
    with tempfile.TemporaryDirectory(prefix="fedistage-import-", ignore_cleanup_errors=True) as directory:
        work = Path(directory)
        texts = []
        total, info = open_pdf(version, work)
        storage.total_path(version).write_text(str(total))
        for page in range(1, total + 1):
            _check_wanted(version)
            if time.monotonic() > deadline:
                raise sandbox.SandboxTimeout("total")
            image, text = _render_page(work, page)
            _check_wanted(version)  # its folder is gone, do not write into it
            image.save(storage.image_path(version, page), "PNG")
            _link_card(image).save(storage.card_path(version, page), "PNG")
            texts.append(text)
        headings = _titles_of_first_page(work)
        # Last and optional: whatever the remaining time allows.
        for page in range(1, total + 1):
            if time.monotonic() > deadline:
                break
            vector = vectors.make(work, page)
            _check_wanted(version)
            if vector:
                storage.write(storage.vector_path(version, page), vector)
        vectors.mark_light(version)
        vectors.forget_pictures()
    return texts, info, headings


def _suggest_details(version: Version, texts: list[str], info: str, headings: tuple[str, str]) -> None:
    """Fill the draft of a new talk from its file. Existing values stay.

    A talk that was published or imported from elsewhere, or a version that was
    given a title, already has its values.
    """
    talk = Talk.objects.get(pk=version.talk_id)
    current = Version.objects.get(pk=version.pk)
    if (
        talk.current_id
        or Origin.objects.filter(talk=talk).exists()
        or current.title != suggest.file_title(current.source_name)
        # An earlier draft of this talk was already checked or filled.
        or talk.versions.filter(state=Version.State.READY).exclude(pk=version.pk).exists()
    ):
        return
    heading, subtitle = headings
    Version.objects.filter(pk=version.pk).update(
        title=heading or current.title, language=suggest.language(texts) or current.language
    )
    known = known_talks(talk.owner_id).exclude(event="")
    description, tags = suggest.keywords(info)
    publishing.save_details(
        talk,
        talk.date or suggest.date(texts[0]),
        talk.event or suggest.event(texts[0], list(known.values_list("event", flat=True).distinct())),
        talk.description or description,
        talk.tags or tags,
        subtitle=talk.subtitle or subtitle,
    )


def _remove_outputs(version: Version) -> None:
    storage.total_path(version).unlink(missing_ok=True)
    for pattern in ("slide-*.png", "slide-*.webp", "slide-*.svgz", "card-*.png"):
        for path in storage.version_dir(version).glob(pattern):
            path.unlink(missing_ok=True)


def process_version(version: Version) -> None:
    """Import the stored source file. Ends in state `ready` or `failed`."""
    unpublished = Version.objects.filter(pk=version.pk).exclude(state=Version.State.PUBLISHED)
    if not unpublished.exists():
        if not Version.objects.filter(pk=version.pk).exists():
            _remove_cancelled(version)
        return
    try:
        _remove_outputs(version)
        texts, info, headings = _extract(version)
        with transaction.atomic():
            _check_wanted(version)
            Slide.objects.filter(version=version).delete()
            Slide.objects.bulk_create(
                Slide(version=version, position=position, text=text)
                for position, text in enumerate(texts, start=1)
            )
            try:
                with transaction.atomic():
                    _suggest_details(version, texts, info, headings)
            except Exception as error:  # the message could quote the document
                log.warning("No suggestions for version %s: %s", version.pk, type(error).__name__)
            unpublished.update(state=Version.State.READY, error="")
    except ImportCancelled:
        pass
    except ImportFailed as error:
        _fail(version, str(error))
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
    if Version.objects.filter(pk=version.pk).exists():
        version.refresh_from_db(fields=["state", "error", "title", "language"])
    else:
        _remove_cancelled(version)


def _remove_cancelled(version: Version) -> None:
    """A step that was still running during the cancellation may have written files again."""
    directory = storage.version_dir(version)
    shutil.rmtree(directory, ignore_errors=True)
    if not Talk.objects.filter(pk=version.talk_id).exists():
        shutil.rmtree(directory.parent, ignore_errors=True)


def _fail(version: Version, message: str) -> None:
    _remove_outputs(version)
    Slide.objects.filter(version=version).exclude(version__state=Version.State.PUBLISHED).delete()
    Version.objects.filter(pk=version.pk).exclude(state=Version.State.PUBLISHED).update(
        state=Version.State.FAILED, error=message[:300]
    )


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
