"""Import pipeline with the real tools: both sandboxes, LibreOffice and poppler."""

import importlib.util
import os
import socket
import sys
import tempfile
import zipfile
from io import StringIO
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from PIL import Image

from apps.talks import importer, publishing, sandbox, search, storage, suggest
from apps.talks.models import Talk, Version

DEMO = django_settings.BASE_DIR / "demo"
NAME = "licht-ueber-dem-hackspace"


@pytest.fixture(autouse=True, params=["bwrap", "landlock"])
def isolation(request, settings):
    settings.SANDBOX = request.param
    return request.param


@pytest.fixture(autouse=True)
def files_dir(settings, tmp_path):
    settings.FILES_DIR = tmp_path / "files"


@pytest.fixture
def talk(db):
    return Talk.objects.create(owner=get_user_model().objects.create(username="lea"))


def queue(talk, source_name, content=None):
    version = Version.objects.create(talk=talk, title="Test", source_name=source_name)
    storage.version_dir(version).mkdir(parents=True)
    if content is None:
        content = (DEMO / source_name).read_bytes()
    storage.source_path(version).write_bytes(content)
    return version


def imported(version):
    assert importer.run_pending()
    version.refresh_from_db()
    return version


def polar_pages(version):
    return [slide.position for slide in version.slides.all() if "Polarlicht" in slide.text]


@pytest.mark.parametrize(
    "source_name, count, polar",
    [(f"{NAME}.pdf", 20, 17), (f"{NAME}.pptx", 20, 17), (f"{NAME}.odp", 20, 17), (f"{NAME}-v2.pdf", 21, 18)],
)
def test_demo_files(talk, source_name, count, polar):
    version = imported(queue(talk, source_name))
    assert (version.state, version.error) == (Version.State.READY, "")
    assert [slide.position for slide in version.slides.all()] == list(range(1, count + 1))
    assert polar_pages(version) == [polar]
    assert storage.import_progress(version) == (count, count)
    assert {slide.alt_text for slide in version.slides.all()} == {""}
    with Image.open(storage.image_path(version, polar)) as image:
        assert image.width == 1600 and abs(image.height - 900) <= 1  # PPTX rounds the page size
        colors = image.getcolors(image.width * image.height)
        assert sum(n for n, (r, g, b) in colors if g > 180 and r < 130 and b < 200) > 2000
    with Image.open(storage.card_path(version, polar)) as card:
        assert card.size == (1200, 630)
    assert not importer.run_pending()


@pytest.mark.parametrize("target", ["odp", "pptx"])
def test_hidden_slides_and_notes_stay_private(talk, tmp_path, monkeypatch, target):
    spec = importlib.util.spec_from_file_location("make_demo", DEMO / "make_demo.py")
    make_demo = importlib.util.module_from_spec(spec)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)  # keep demo/ clean
    spec.loader.exec_module(make_demo)
    deck = make_demo.Deck()
    deck.page([deck.text(2, 2, 20, 3, ["Sichtbar"], 30)], notes="GEHEIMNOTIZ")
    deck.page([deck.text(2, 2, 20, 3, ["VERSTECKT"], 30)], hidden=True)
    source = tmp_path / "private.fodp"
    source.write_text(deck.xml(), encoding="utf-8")
    converted = make_demo.convert(source, target, tmp_path)
    # Make sure the private parts survived into the file that gets imported.
    with zipfile.ZipFile(converted) as archive:
        raw = b"".join(archive.read(name) for name in archive.namelist())
    assert b"GEHEIMNOTIZ" in raw and b"VERSTECKT" in raw

    version = imported(queue(talk, converted.name, converted.read_bytes()))
    assert version.state == Version.State.READY, version.error
    assert [slide.text for slide in version.slides.all()] == ["Sichtbar"]


def keynote_file():
    return (django_settings.BASE_DIR / "tests" / "data" / "fixture.key").read_bytes()


def test_keynote_keeps_hidden_content_private(talk):
    """The fixture has a skipped slide, a switched-off title, notes and a colon in an image name."""
    version = imported(queue(talk, "talk.key", keynote_file()))
    assert (version.state, version.error) == (Version.State.READY, "")
    texts = [" ".join(slide.text.split()) for slide in version.slides.all()]
    assert texts == ["Sichtbarer Titel Sichtbarer Text", "Letzte Folie"]
    with Image.open(storage.image_path(version, 1)) as image:
        colors = image.getcolors(image.width * image.height)
        assert sum(n for n, (r, g, b) in colors if g > 160 and r < 80 and b < 130) > 500  # the image


@pytest.mark.parametrize(
    "entry, message",
    [("index.apxl", "Keynote-Format"), ("Index.zip", "Keynote-Format"), ("Index/Document.iwa", "beschädigt")],
)
def test_unusable_keynote_files(talk, tmp_path, entry, message):
    with zipfile.ZipFile(tmp_path / "x.key", "w") as archive:
        archive.writestr(entry, b"garbage")
    version = imported(queue(talk, "x.key", (tmp_path / "x.key").read_bytes()))
    assert version.state == Version.State.FAILED and message in version.error
    assert not version.slides.exists()


def test_keynote_with_other_page_count_fails(talk, monkeypatch):
    prepare = importer._prepare_keynote
    monkeypatch.setattr(importer, "_prepare_keynote", lambda work: prepare(work) + 1)
    version = imported(queue(talk, "talk.key", keynote_file()))
    assert version.state == Version.State.FAILED and "als PDF" in version.error
    assert not list(storage.version_dir(version).glob("*.png"))


@pytest.mark.parametrize(
    "source_name, content",
    [
        ("kaputt.pdf", b"%PDF-1.7\nnot really a document"),
        ("text.pdf", b"just text"),
        ("kaputt.pptx", b"PK\x03\x04garbage"),
        ("falsch.odp", (DEMO / f"{NAME}.pptx").read_bytes()),
        ("falsch.exe", b"MZ"),
    ],
)
def test_broken_files_fail(talk, source_name, content):
    version = imported(queue(talk, source_name, content))
    assert version.state == Version.State.FAILED
    assert version.error
    assert not version.slides.exists()
    assert not list(storage.version_dir(version).glob("*.png"))


def test_limits(talk, settings):
    settings.MAX_SLIDES = 19
    version = imported(queue(talk, f"{NAME}.pdf"))
    assert version.state == Version.State.FAILED and "19 Folien" in version.error
    settings.MAX_UPLOAD_BYTES = 10
    version = imported(queue(talk, f"{NAME}.pdf"))
    assert version.state == Version.State.FAILED and "größer" in version.error


@pytest.mark.parametrize("binary", ["/nonexistent/bwrap", "/usr/bin/false"])
def test_missing_or_broken_sandbox_fails_closed(talk, monkeypatch, isolation, binary):
    monkeypatch.setattr(sandbox, "BWRAP" if isolation == "bwrap" else "JAIL", binary)
    version = imported(queue(talk, f"{NAME}.pdf"))
    assert version.state == Version.State.FAILED
    assert "geschützte Verarbeitung" in version.error
    assert not version.slides.exists()


def test_sandbox_has_no_network(tmp_path, isolation):
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        socket.create_connection(("127.0.0.1", port), timeout=2).close()  # reachable outside
        probe = (
            "import socket\n"
            "try:\n"
            f"    socket.create_connection(('127.0.0.1', {port}), timeout=2)\n"
            "except OSError:\n"
            "    print('blocked')\n"
            "else:\n"
            "    print('connected')\n"
        )
        output = sandbox.run(["/usr/bin/python3", "-I", "-c", probe], tmp_path, timeout=30)
    assert output.splitlines() == ["blocked"]


def test_sandbox_cannot_read_neighbours_or_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("DJANGO_SECRET_KEY", "secret")
    work, neighbour = tmp_path / "work", tmp_path / "neighbour"
    work.mkdir()
    neighbour.mkdir()
    (work / "own.txt").write_text("own")
    (neighbour / "other.txt").write_text("other")
    probe = (
        "import os\n"
        "def readable(path):\n"
        "    try:\n"
        "        open(path).close()\n"
        "        return True\n"
        "    except OSError:\n"
        "        return False\n"
        "print(open('/work/own.txt').read())\n"
        f"print(readable({str(neighbour / 'other.txt')!r}))\n"
        f"print(readable({str(django_settings.BASE_DIR / 'manage.py')!r}))\n"
        "print('DJANGO_SECRET_KEY' in os.environ)\n"
        "print(os.access('/usr', os.W_OK))\n"
    )
    output = sandbox.run(["/usr/bin/python3", "-I", "-c", probe], work, timeout=30)
    assert output.split() == ["own", "False", "False", "False", "False"]


ATTACKS = """
import os, resource, sys
victim, parent = sys.argv[1], int(sys.argv[2])
for name, attack in [
    ("write", lambda: open(victim, "a")),
    ("truncate", lambda: os.truncate(victim, 0)),
    ("open-truncate", lambda: os.open(victim, os.O_RDONLY | os.O_TRUNC)),
    ("delete", lambda: os.unlink(victim)),
    ("chmod", lambda: os.chmod(victim, 0)),
    ("kill", lambda: os.kill(parent, 0)),
    ("environ", lambda: open(f"/proc/{parent}/environ", "rb").read()),
    ("limits", lambda: resource.prlimit(parent, resource.RLIMIT_CPU)),
]:
    try:
        attack()
    except (OSError, ValueError):
        continue
    print(name)
print("done")
"""


@pytest.fixture
def data_dir():
    """Like the application data: outside /tmp."""
    parent = django_settings.BASE_DIR / "var"
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as directory:
        yield Path(directory)


def test_sandbox_cannot_list_tmp(tmp_path):
    probe = "import os\ntry:\n    print(len(os.listdir('/tmp')))\nexcept OSError:\n    print(0)\n"
    assert sandbox.run(["/usr/bin/python3", "-I", "-c", probe], tmp_path, timeout=30).strip() == "0"


def test_sandbox_cannot_harm_the_service(tmp_path, data_dir):
    work = tmp_path / "work"
    work.mkdir()
    victim = data_dir / "db.sqlite3"
    victim.write_text("data")
    mode = victim.stat().st_mode
    output = sandbox.run(
        ["/usr/bin/python3", "-I", "-c", ATTACKS, str(victim), str(os.getpid())], work, timeout=30
    )
    assert output.split() == ["done"]
    assert victim.read_text() == "data" and victim.stat().st_mode == mode


def test_sandbox_timeout(tmp_path):
    with pytest.raises(sandbox.SandboxTimeout):
        sandbox.run(["/usr/bin/sleep", "30"], tmp_path, timeout=1)


def test_output_symlinks_are_not_followed(tmp_path):
    (tmp_path / "secret").write_text("secret")
    (tmp_path / "page.txt").symlink_to(tmp_path / "secret")
    with pytest.raises(importer.ImportFailed):
        importer._read_output(tmp_path / "page.txt", 100)


def test_run_imports_requeues_stuck_jobs(talk):
    version = queue(talk, f"{NAME}.pdf")
    Version.objects.filter(pk=version.pk).update(state=Version.State.PROCESSING)
    call_command("run_imports", "--once")
    version.refresh_from_db()
    assert version.state == Version.State.READY


def test_demo_command_is_idempotent(db):
    first, second = StringIO(), StringIO()
    call_command("demo", stdout=first)
    call_command("demo", stdout=second)
    talk = Talk.objects.get()
    assert first.getvalue() == second.getvalue() == f"/p/{talk.id}/\n"
    assert [v.number for v in talk.versions.order_by("number")] == [1, 2]
    assert talk.current.number == 2
    assert not talk.owner.has_usable_password()
    hits = search.search("Polarlicht")
    assert [talk.current.slides.get(pk=pk).position for pk in hits] == [18]


def test_demo_command_refuses_production(db, settings):
    settings.PRODUCTION = True
    with pytest.raises(CommandError):
        call_command("demo")
    assert not Talk.objects.exists()


def upload(talk, source_name, content, language="de"):
    """A version as the upload form creates it: titled by the file name."""
    version = queue(talk, source_name, content)
    version.title = suggest.file_title(source_name)
    version.language = language
    version.save()
    return version


def make_demo_module(monkeypatch):
    spec = importlib.util.spec_from_file_location("make_demo", DEMO / "make_demo.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)  # keep demo/ clean
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("target", ["pdf", "pptx", "odp"])
def test_details_are_suggested_from_the_file(talk, tmp_path, monkeypatch, target):
    make_demo = make_demo_module(monkeypatch)
    deck = make_demo.Deck()
    deck.page(
        [
            deck.text(2, 2, 24, 3, ["Licht im Hackspace"], 40),
            deck.text(2, 8, 24, 2, ["Chaos Camp, 25. März 2025"], 16),
            deck.text(2, 11, 24, 2, ["Wie wir das Licht in der Nacht sehen und nicht verlieren"], 16),
        ]
    )
    meta = (
        '<office:meta xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0">'
        "<dc:subject>Über Licht</dc:subject><meta:keyword>Licht</meta:keyword>"
        "<meta:keyword>Nacht</meta:keyword></office:meta>"
    )
    xml = deck.xml().replace("<office:automatic-styles", f"{meta}<office:automatic-styles", 1)
    source = tmp_path / "talk.fodp"
    source.write_text(xml, encoding="utf-8")
    converted = make_demo.convert(source, target, tmp_path)
    Talk.objects.create(owner=talk.owner, event="Chaos Camp")

    version = imported(upload(talk, f"talk.{target}", converted.read_bytes(), language="en"))
    talk.refresh_from_db()
    assert (version.title, version.language) == ("Licht im Hackspace", "de")
    assert (talk.date, talk.event) == ("2025-03-25", "Chaos Camp")
    if target != "pdf":  # the demo converter does not carry document properties into its PDF
        assert (talk.description, talk.tags) == ("Über Licht", "Licht, Nacht")


def test_keywords_of_a_pdf_become_tags(talk, monkeypatch):
    run = sandbox.run

    def with_metadata(argv, *args, **kwargs):
        output = run(argv, *args, **kwargs)
        return f"Subject: Über Licht\nKeywords: Licht, Nacht\n{output}" if "pdfinfo" in argv[0] else output

    monkeypatch.setattr(sandbox, "run", with_metadata)
    version = imported(upload(talk, "talk.pdf", (DEMO / f"{NAME}.pdf").read_bytes()))
    talk.refresh_from_db()
    assert version.title == "Licht über dem Hackspace"
    assert (talk.description, talk.tags) == ("Über Licht", "Licht, Nacht")


def test_event_of_someone_elses_draft_is_not_suggested(talk, monkeypatch):
    other = get_user_model().objects.create(username="sam")
    Talk.objects.create(owner=other, event="Hackspace")
    imported(upload(talk, "talk.pdf", (DEMO / f"{NAME}.pdf").read_bytes()))
    talk.refresh_from_db()
    assert talk.event == ""


def test_existing_values_stay(talk):
    talk.event, talk.date = "Eigene Angabe", "2001"
    talk.save()
    imported(upload(talk, "talk.pdf", (DEMO / f"{NAME}.pdf").read_bytes()))
    talk.refresh_from_db()
    assert (talk.event, talk.date) == ("Eigene Angabe", "2001")


def test_a_second_draft_keeps_what_was_checked(talk):
    content = (DEMO / f"{NAME}.pdf").read_bytes()
    imported(upload(talk, "talk.pdf", content))
    Talk.objects.filter(pk=talk.pk).update(event="")
    version = imported(upload(talk, "talk.pdf", content, language="en"))
    assert (version.title, version.language) == ("talk", "en")


@pytest.mark.parametrize("broken", ["title", "date"])
def test_failing_suggestions_do_not_fail_the_import(talk, monkeypatch, broken):
    def fail(*args):
        raise ValueError("broken")

    monkeypatch.setattr(suggest, broken, fail)
    version = imported(upload(talk, "talk.pdf", (DEMO / f"{NAME}.pdf").read_bytes()))
    assert (version.state, version.error) == (Version.State.READY, "")
    assert version.slides.count() == 20


def test_cancelled_while_processing(talk, monkeypatch):
    version = queue(talk, f"{NAME}.pdf")
    render = importer._render_page
    pages = []

    def cancel_after_first_page(work, page):
        pages.append(page)
        result = render(work, page)
        publishing.discard(version)
        return result

    monkeypatch.setattr(importer, "_render_page", cancel_after_first_page)
    assert importer.run_pending()
    assert pages == [1]
    assert not Version.objects.filter(pk=version.pk).exists()
    assert not storage.version_dir(version).exists()
