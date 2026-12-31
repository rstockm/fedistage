"""Import of a prepared archive with an invented set of talks."""

import hashlib
import json
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from PIL import Image

from apps.talks import importer, publishing, storage
from apps.talks.models import Origin, Slide, Talk, Version

from .test_pages import files, html, make_version, owner  # noqa: F401

pytestmark = pytest.mark.django_db
LEA = "lea@social.example"


def entry(number, **changes):
    content = f"%PDF-{number}".encode()
    return {
        "id": number,
        "url": f"https://slides.example/{number}",
        "title": f"Vortrag {number}",
        "language": "de",
        "talk_date": "2007",
        "talk_date_confidence": "certain",
        "event": "LIBER",
        "uploaded_at": "2012-05-16T09:29:08+00:00",
        "description": "Eigener Text",
        "ai_description": "Von einer Maschine",
        "tags": ["METS", "Goobi"],
        "stats": {"views": 1844, "likes": 0, "downloads": 5},
        "pdf": {"sha256": hashlib.sha256(content).hexdigest()},
    } | changes


@pytest.fixture
def archive(tmp_path):
    def write(*entries, **changes):
        (tmp_path / "pdf").mkdir(exist_ok=True)
        for item in entries:
            if item["id"].isdecimal():
                (tmp_path / "pdf" / f"{item['id']}.pdf").write_bytes(f"%PDF-{item['id']}".encode())
        manifest = {
            "format": "slideshare-archive/1",
            "collected_at": "2026-12-28T23:44:15.122Z",
            "talks": list(entries),
        }
        (tmp_path / "manifest.json").write_text(json.dumps(manifest | changes))
        return tmp_path

    return write


@pytest.fixture(autouse=True)
def processed(monkeypatch):
    """Stand in for the sandbox, which test_import covers. Returns the processed files."""
    seen = []

    def process(version):
        seen.append(version.source_name)
        broken = storage.source_path(version).read_bytes() == b"%PDF-666"
        if not broken:
            Slide.objects.create(version=version, position=1, text="Titel")
            Image.new("RGB", (1200, 630)).save(storage.card_path(version, 1))
        version.state = Version.State.FAILED if broken else Version.State.READY
        version.error = "Kaputt." if broken else ""
        version.save()

    monkeypatch.setattr(importer, "process_version", process)
    return seen


def run(directory, *args, person=LEA, fails=None):
    out = StringIO()
    if fails:
        with pytest.raises(CommandError, match=fails):
            call_command("import_archive", directory, *args, owner=person, stdout=out)
    else:
        call_command("import_archive", directory, *args, owner=person, stdout=out)
    return out.getvalue()


def test_import_keeps_everything_and_stays_private(client, owner, archive):  # noqa: F811
    output = run(archive(entry("2", talk_date="2009-03", talk_date_confidence="likely"), entry("1")))
    assert "2 of 2 talks" in output
    assert "only likely:\n  2009-03  2 Vortrag 2" in output
    first, second = Talk.objects.order_by("created_at")  # old talks first
    assert (first.date, first.event, first.tags) == ("2007", "LIBER", "METS, Goobi")
    assert first.description == "Eigener Text" and second.date == "2009-03"
    assert first.versions.get().title == "Vortrag 1" and first.current is None
    assert "Vortrag 1" not in html(client.get("/"))
    client.force_login(owner)
    assert "Vortrag 1" in html(client.get("/meine/"))


def test_publish_later_without_processing_again(client, owner, archive, processed):  # noqa: F811
    path = archive(entry("1"))
    run(path)
    assert "published" in run(path, "--publish")
    assert processed == ["1.pdf"]
    talk = Talk.objects.get()
    assert talk.status_id == ""  # nothing was announced
    page = html(client.get(f"/p/{talk.pk}/"))
    assert "Zuerst auf Slideshare" in page and 'href="https://slides.example/1"' in page
    assert "16. Mai 2012" in page and "1.844 Aufrufe" in page and "5 Downloads" in page
    assert "Stand 29. Dezember 2026" in page
    assert "0 Likes" not in page and "Von einer Maschine" not in page
    english = html(client.get(f"/p/{talk.pk}/", headers={"Accept-Language": "en"}))
    assert "First on Slideshare" in english and "1,844 views" in english


def test_missing_consent_does_not_stop_the_others(owner, archive):  # noqa: F811
    path = archive(entry("1"), entry("2"))
    run(path)
    first, second = Talk.objects.order_by("created_at")
    publishing.add_speaker(first, "Kim")
    output = run(path, "--publish", fails="1 talks failed")
    assert "consent of co-speakers missing: Kim" in output
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.current is None and second.current


def test_only_upload_known(client, owner, archive):  # noqa: F811
    item = entry(
        "1", talk_date="2012-05-16", talk_date_confidence="upload", description="", tags=[], event=""
    )
    run(archive(item), "--publish")
    assert Talk.objects.get().date == ""
    assert "hochgeladen am 16. Mai 2012" in html(client.get("/"))


def test_repeating_keeps_changes_of_the_owner(owner, archive, processed):  # noqa: F811
    path = archive(entry("1"), entry("2"))
    run(path, "--publish")
    changed, withdrawn = Talk.objects.order_by("created_at")
    publishing.save_details(changed, "2008-11", "Anderswo", "", "")
    publishing.withdraw(withdrawn)
    output = run(path, "--publish")
    assert "exists" in output and "withdrawn" in output
    assert Talk.objects.count() == 2 and len(processed) == 2
    changed.refresh_from_db()
    withdrawn.refresh_from_db()
    assert (changed.date, changed.event) == ("2008-11", "Anderswo")
    assert withdrawn.withdrawn_at


def test_failure_does_not_stop_the_others(owner, archive, processed):  # noqa: F811
    path = archive(entry("666"), entry("7"))
    output = run(path, "--publish", fails="1 talks failed")
    assert "FAILED  666 Vortrag 666: Kaputt." in output and "published" in output
    run(path, "--publish", fails="1 talks failed")
    assert processed == ["666.pdf", "7.pdf", "666.pdf"]
    assert Talk.objects.count() == 2


@pytest.mark.parametrize("state", ["queued", "processing"])
def test_interrupted_import_is_resumed(owner, archive, processed, state):  # noqa: F811
    path = archive(entry("1"))
    run(path)
    Slide.objects.all().delete()
    Version.objects.update(state=state)
    run(path, "--publish")
    assert len(processed) == 2 and Talk.objects.get().current


def test_draft_finished_by_the_worker_is_found(owner, archive, processed):  # noqa: F811
    path = archive(entry("1"))
    run(path)
    Slide.objects.all().delete()
    Version.objects.update(state="queued")  # as run_imports does when it starts
    assert importer.run_pending()
    run(path, "--publish")
    assert len(processed) == 2 and Talk.objects.count() == 1


def test_dry_run_and_only(owner, archive):  # noqa: F811
    path = archive(entry("1"), entry("2"), entry("3", title="x" * 201))
    (path / "pdf" / "2.pdf").unlink()
    output = run(path, "--dry-run", fails="2 talks failed")
    assert "new" in output and "the PDF is missing" in output and "longer than 200" in output
    assert not Talk.objects.exists()
    run(path, "--only", "1")
    assert Origin.objects.get().url.endswith("/1")
    run(path, "--only", "99", fails="Not in the archive: 99")


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"id": "../1"}, "not a number"),
        ({"url": "javascript:alert(1)"}, "https://"),
        ({"talk_date": "2009-02-31"}, "wrong date"),
        ({"talk_date": "2009-3"}, "wrong date"),
        ({"talk_date": "2009-03-01-02"}, "wrong date"),
        ({"uploaded_at": "gestern"}, "wrong upload time"),
        ({"stats": {"views": -1, "likes": 0, "downloads": 0}}, "wrong numbers"),
        ({"stats": {}}, "incomplete entry"),
        ({"pdf": {"sha256": "0"}}, "checksum"),
        ({"language": "fr"}, "unknown language"),
    ],
)
def test_wrong_entries_are_explained(owner, archive, changes, message):  # noqa: F811
    assert message in run(archive(entry("1", **changes)), fails="1 talks failed")
    assert not Talk.objects.exists()


def test_wrong_archive_or_account(owner, archive, tmp_path):  # noqa: F811
    run(tmp_path, fails="No readable manifest")
    path = archive(entry("1"))
    run(path, person="niemand@social.example", fails="No account")
    run(path)
    get_user_model().objects.create(username="sam@other.example")
    assert "another account" in run(path, person="sam@other.example", fails="failed")
    run(archive(entry("1"), format="other/1"), fails="Unknown format")
    assert Talk.objects.count() == 1


def test_talk_without_origin_shows_none(client, owner):  # noqa: F811
    talk = Talk.objects.create(owner=owner)
    make_version(talk)
    assert "Zuerst auf" not in html(client.get(f"/p/{talk.pk}/"))
