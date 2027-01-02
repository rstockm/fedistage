"""Import pipeline with the real tools: both sandboxes, LibreOffice and poppler."""

import base64
import gzip
import importlib.util
import os
import socket
import sys
import tempfile
import zipfile
from io import BytesIO, StringIO
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from PIL import Image

from apps.talks import importer, publishing, sandbox, search, storage, suggest, vectors
from apps.talks.models import Talk, Version

DEMO = django_settings.BASE_DIR / "demo"
NAME = "licht-ueber-dem-hackspace"

# Produces slides from a document. CI skips these on pull requests that cannot affect the import.
conversion = pytest.mark.conversion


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


@conversion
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


@conversion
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


@conversion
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


@conversion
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


@conversion
def test_run_imports_requeues_stuck_jobs(talk):
    version = queue(talk, f"{NAME}.pdf")
    Version.objects.filter(pk=version.pk).update(state=Version.State.PROCESSING)
    call_command("run_imports", "--once")
    version.refresh_from_db()
    assert version.state == Version.State.READY


@conversion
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


@conversion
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


@conversion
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


@conversion
def test_event_of_someone_elses_draft_is_not_suggested(talk, monkeypatch):
    other = get_user_model().objects.create(username="sam")
    Talk.objects.create(owner=other, event="Hackspace")
    imported(upload(talk, "talk.pdf", (DEMO / f"{NAME}.pdf").read_bytes()))
    talk.refresh_from_db()
    assert talk.event == ""


@conversion
def test_existing_values_stay(talk, monkeypatch):
    monkeypatch.setattr(suggest, "subtitle", lambda layout: "Vorschlag")
    talk.event, talk.date, talk.subtitle = "Eigene Angabe", "2001", "Eigener Untertitel"
    talk.save()
    imported(upload(talk, "talk.pdf", (DEMO / f"{NAME}.pdf").read_bytes()))
    talk.refresh_from_db()
    assert (talk.event, talk.date, talk.subtitle) == ("Eigene Angabe", "2001", "Eigener Untertitel")


@conversion
def test_subtitle_is_suggested(talk, tmp_path, monkeypatch):
    make_demo = make_demo_module(monkeypatch)
    deck = make_demo.Deck()
    deck.page(
        [
            deck.text(2, 2, 24, 3, ["Licht im Hackspace"], 40),
            deck.text(2, 6, 24, 2, ["Ein Jahr Basteln unterm Dach"], 24),
            deck.text(2, 11, 24, 2, ["Lea Beispiel"], 14),
        ]
    )
    source = tmp_path / "talk.fodp"
    source.write_text(deck.xml(), encoding="utf-8")
    imported(upload(talk, "talk.pdf", make_demo.convert(source, "pdf", tmp_path).read_bytes()))
    talk.refresh_from_db()
    assert talk.subtitle == "Ein Jahr Basteln unterm Dach"


@conversion
def test_a_second_draft_keeps_what_was_checked(talk):
    content = (DEMO / f"{NAME}.pdf").read_bytes()
    imported(upload(talk, "talk.pdf", content))
    Talk.objects.filter(pk=talk.pk).update(event="")
    version = imported(upload(talk, "talk.pdf", content, language="en"))
    assert (version.title, version.language) == ("talk", "en")


@conversion
@pytest.mark.parametrize("broken", ["title", "subtitle", "date"])
def test_failing_suggestions_do_not_fail_the_import(talk, monkeypatch, broken):
    def fail(*args):
        raise ValueError("broken")

    monkeypatch.setattr(suggest, broken, fail)
    version = imported(upload(talk, "talk.pdf", (DEMO / f"{NAME}.pdf").read_bytes()))
    assert (version.state, version.error) == (Version.State.READY, "")
    assert version.slides.count() == 20


def svg(version, position):
    return gzip.decompress(storage.vector_path(version, position).read_bytes())


@conversion
@pytest.mark.parametrize("source_name", [f"{NAME}.pdf", f"{NAME}.pptx", f"{NAME}.odp"])
def test_slides_become_vector_graphics(talk, source_name):
    version = imported(queue(talk, source_name))
    assert vectors.positions(version) == set(range(1, 21))
    page = svg(version, 17)
    assert b'<rect width="100%" height="100%" fill="#fff"/>' in page
    assert b"<script" not in page and b"<text" not in page


@conversion
@pytest.mark.parametrize("limit", ["MAX_SVG_BYTES", "MAX_STORED_BYTES"])
def test_too_large_vector_graphics_fall_back_to_pictures(talk, monkeypatch, limit):
    monkeypatch.setattr(vectors, limit, 1000)
    version = imported(queue(talk, f"{NAME}.pdf"))
    assert (version.state, version.slides.count()) == (Version.State.READY, 20)
    assert not vectors.exist(version)


@conversion
def test_vector_graphics_on_request(talk):
    version = imported(queue(talk, f"{NAME}.pptx"))
    publishing.publish(version)
    vectors.remove(version)
    before = {path.name: path.read_bytes() for path in storage.version_dir(version).glob("*.png")}
    texts = list(version.slides.values_list("text", flat=True))
    call_command("vector_slides", owner="lea", stdout=StringIO())
    assert vectors.requested(version)
    call_command("run_imports", "--once")
    assert vectors.positions(version) == set(range(1, 21)) and not vectors.requested(version)
    assert before == {path.name: path.read_bytes() for path in storage.version_dir(version).glob("*.png")}
    assert texts == list(version.slides.values_list("text", flat=True))


@conversion
def test_failed_request_keeps_the_pictures(talk):
    version = imported(queue(talk, f"{NAME}.pdf"))
    publishing.publish(version)
    vectors.remove(version)
    version.slides.last().delete()  # the file no longer fits
    vectors.request(version)
    assert vectors.run_pending() and not vectors.run_pending()
    assert vectors.failed(version) and not vectors.exist(version)
    version.refresh_from_db()
    assert version.state == Version.State.PUBLISHED


@conversion
def test_changed_mind_during_the_work(talk, monkeypatch):
    version = imported(queue(talk, f"{NAME}.pdf"))
    vectors.remove(version)
    vectors.request(version)
    make = vectors.make

    def cancel(work, page):
        vectors.remove(version)
        return make(work, page)

    monkeypatch.setattr(vectors, "make", cancel)
    assert vectors.run_pending()
    assert not vectors.exist(version) and not vectors.failed(version)


@conversion
def test_links_planted_by_a_tool_are_not_followed(talk, tmp_path, monkeypatch):
    version = imported(queue(talk, f"{NAME}.pdf"))
    vectors.remove(version)
    vectors.request(version)
    victim = tmp_path / "secret"
    victim.write_text("secret")
    make = vectors.make

    def plant(work, page):
        for name in (str(page), f"{page}.svgz"):
            (work / name).symlink_to(victim)
        return make(work, page)

    monkeypatch.setattr(vectors, "make", plant)
    assert vectors.run_pending()
    assert victim.read_text() == "secret"
    assert b"</svg>" in svg(version, 1)


def embedded(image):
    output = BytesIO()
    image.save(output, "PNG")
    return b"data:image/png;base64," + base64.b64encode(output.getvalue())


def decoded(address):
    kind, data = address.split(b";base64,")
    return kind, Image.open(BytesIO(base64.b64decode(data)))


def test_pictures_inside_vector_graphics_become_light():
    noise = [Image.effect_noise((400, 300), 30) for _ in range(3)]
    photo = embedded(Image.merge("RGB", noise))
    light = vectors._lighter(photo)
    kind, image = decoded(light)
    assert kind == b"data:image/webp" and image.size == (400, 300) and len(light) < len(photo) * 0.7
    # A mask decides what is visible: nothing may change.
    mask = Image.linear_gradient("L")
    kind, image = decoded(vectors._lighter(embedded(mask)))
    assert image.convert("L").tobytes() == mask.tobytes()
    broken = b"data:image/png;base64,AAAA"
    assert vectors._lighter(broken) == broken
    png = base64.b64decode(photo.split(b",")[1])
    cut = png.index(b"IDAT") + 2000
    damaged = b"data:image/png;base64," + base64.b64encode(png[:cut] + bytes(5000))
    assert vectors._lighter(damaged) == damaged


def test_packing_pictures_has_limits(monkeypatch):
    clear = Image.effect_noise((200, 100), 40).convert("RGBA")
    clear.putalpha(Image.linear_gradient("L").resize((200, 100)))
    first, second = embedded(clear), embedded(clear.rotate(180))
    page = b'<svg><image href="' + first + b'"/><image href="' + second + b'"/></svg>'
    light = vectors._lighten(page)
    assert light.count(b"image/webp") == 2
    kind, image = decoded(vectors._lighter(first))
    assert image.convert("RGBA").getchannel("A").tobytes() == clear.getchannel("A").tobytes()
    monkeypatch.setattr(vectors, "MAX_PAGE_PIXELS", 30_000)  # enough for one of them
    light = vectors._lighten(page)
    assert light.count(b"image/webp") == 1 and second in light
    vectors.forget_pictures()
    monkeypatch.setattr(storage, "MAX_PIXELS", 10_000)
    assert vectors._lighten(page) == page


def test_heavy_jpegs_become_smaller(monkeypatch):
    def jpeg(image, quality=95):
        output = BytesIO()
        image.save(output, "JPEG", quality=quality)
        return b"data:image/jpeg;base64," + base64.b64encode(output.getvalue())

    noise = Image.merge("RGB", [Image.effect_noise((2400, 1600), 20) for _ in range(3)])
    heavy = jpeg(noise)
    page = b'<svg><image width="2400" height="1600" xlink:href="' + heavy + b'"/></svg>'
    light = vectors._lighten(page)
    assert b'preserveAspectRatio="none" xlink:href="data:image/webp' in light
    kind, image = decoded(vectors._lighter(heavy))
    assert kind == b"data:image/webp" and image.size == (1920, 1280)
    # Small ones and other colour spaces stay as they are.
    for other in (jpeg(noise.resize((200, 100))), jpeg(noise.convert("CMYK")), jpeg(noise.convert("L"))):
        assert vectors._lighter(other) == other
    assert vectors._pixels(jpeg(noise.resize((200, 100)))) == 0
    thin = jpeg(Image.merge("RGB", [Image.effect_noise((60000, 12), 90) for _ in range(3)]))
    assert vectors._lighter(thin)
    vectors.forget_pictures()
    monkeypatch.setattr(storage, "MAX_PIXELS", 1000)
    assert vectors._lighten(page) == page


@conversion
def test_older_vector_graphics_are_made_again_once(talk):
    version = imported(queue(talk, f"{NAME}.pdf"))
    publishing.publish(version)
    assert vectors.request_light() == 0  # new ones are light already
    marker = storage.version_dir(version) / "vector-light-2"
    marker.unlink()
    storage.vector_path(version, 1).write_bytes(gzip.compress(b"<svg>old</svg>"))
    assert vectors.request_light() == 1 and vectors.run_pending()
    assert b"old" not in svg(version, 1) and vectors.request_light() == 0
    # If that fails the earlier ones stay, and it is not tried for ever.
    marker.unlink()
    version.slides.last().delete()
    assert vectors.request_light() == 1 and vectors.run_pending()
    assert vectors.exist(version) and not vectors.failed(version) and vectors.request_light() == 0
    vectors.remove(version)
    marker.unlink()
    assert vectors.request_light() == 0  # pictures only is a choice


def test_unusable_requests_do_not_stop_the_worker(talk, settings):
    version = Version.objects.create(talk=talk, title="No files", source_name="x.pdf")
    vectors.request(version)
    (settings.FILES_DIR / "vector-requests" / "garbage").touch()
    assert vectors.run_pending() and vectors.run_pending()
    assert not vectors.run_pending()


@conversion
def test_cropped_pages_look_the_same_in_both_forms(talk):
    page = b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 800 600]/CropBox[100 100 500 300]>>"
    objects = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>", page]
    body = b"".join(b"%d 0 obj%bendobj\n" % (n, content) for n, content in enumerate(objects, start=1))
    version = imported(queue(talk, "crop.pdf", b"%PDF-1.4\n" + body + b"trailer<</Root 1 0 R>>\n%%EOF"))
    assert version.state == Version.State.READY, version.error
    with Image.open(storage.image_path(version, 1)) as image:
        assert image.size == (1600, 800)
    assert b'viewBox="0 0 400 200"' in svg(version, 1)


@conversion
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


@conversion
def test_cancelling_while_vector_graphics_are_made(talk, monkeypatch):
    version = queue(talk, f"{NAME}.pdf")
    make = vectors.make

    def cancel(work, page):
        publishing.discard(version)
        return make(work, page)

    monkeypatch.setattr(vectors, "make", cancel)
    assert importer.run_pending()
    assert not Version.objects.exists() and not storage.version_dir(version).exists()


@conversion
def test_talk_deleted_while_processing(talk, monkeypatch):
    version = queue(talk, f"{NAME}.pdf")
    render = importer._render_page

    def delete_after_first_page(work, page):
        result = render(work, page)
        publishing.delete_talk(version.talk)
        return result

    monkeypatch.setattr(importer, "_render_page", delete_after_first_page)
    assert importer.run_pending()
    assert not Version.objects.exists() and not storage.version_dir(version).parent.exists()
