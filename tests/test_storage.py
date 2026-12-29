"""The same behavior with the local and an S3-compatible store, and what happens if it fails."""

import io
import json
import os
import subprocess
import sys
import threading
import time

import pytest
from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from PIL import Image

from apps.talks import importer, publishing, storage
from apps.talks.models import SlidePost, Talk, Version

from .fakes3 import BUCKET, KEY_ID, FakeS3

pytestmark = pytest.mark.django_db
SECRET = "geheimer-schluessel"


@pytest.fixture
def s3(settings):
    pytest.importorskip("storages")
    fake = FakeS3()
    options = {
        "endpoint_url": fake.url,
        "region_name": "garage",
        "bucket_name": BUCKET,
        "location": "instanz",
        "addressing_style": "path",
        "access_key": KEY_ID,
        "secret_key": SECRET,
    }
    store = {"BACKEND": "apps.talks.s3_store.S3Store", "OPTIONS": options}
    settings.STORAGES = settings.STORAGES | {"s3": store}
    yield fake
    fake.close()


@pytest.fixture
def s3_in_use(s3, settings):
    settings.FILES_STORAGE = "s3"
    return s3


@pytest.fixture(params=["local", "s3"])
def store(request, settings):
    if request.param == "s3":
        request.getfixturevalue("s3")
    settings.FILES_STORAGE = request.param
    return request.param


@pytest.fixture(autouse=True)
def fresh_guard(monkeypatch):
    monkeypatch.setattr(storage, "guard", storage._Guard())


@pytest.fixture(autouse=True)
def tools(monkeypatch):
    """The document tools only run on Linux (test_import.py); here two pages are enough."""
    monkeypatch.setattr(importer, "STORE_RETRY_DELAYS", (0, 0, 0))
    monkeypatch.setattr(importer.sandbox, "check", lambda work: None)
    monkeypatch.setattr(importer, "_page_count", lambda work: 2)
    image = Image.new("RGB", (1600, 900), (20, 200, 90))
    monkeypatch.setattr(importer, "_render_page", lambda work, page: (image, f"Folie {page}"))


@pytest.fixture
def owner():
    return get_user_model().objects.create(username="lea@social.example")


def upload(client, owner, url="/hochladen/"):
    client.force_login(owner)
    file = SimpleUploadedFile("vortrag.pdf", b"%PDF-1.7 test")
    return client.post(url, {"file": file}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")


def imported(client, owner, publish=True):
    assert upload(client, owner).status_code == 200
    version = Version.objects.get(state=Version.State.QUEUED)
    assert importer.run_pending()
    version.refresh_from_db()
    assert version.state == Version.State.READY, version.error
    return publishing.publish(version) if publish else version


def image_url(version, file="image.png", position=1):
    return f"/p/{version.talk_id}/v/{version.number}/s/{position}/{file}"


# --- the same with both stores ---


def test_from_upload_to_withdrawal(client, owner, store, django_user_model):
    version = imported(client, owner, publish=False)
    assert not list(django_settings.STATE_DIR.glob("incoming/*"))
    assert not list(django_settings.STATE_DIR.glob("progress/*"))

    preview = f"/entwurf/{version.pk}/bild/1.png"
    assert client.get(preview)["Cache-Control"] == "private, no-store"
    assert client.get(f"/entwurf/{version.pk}/bild/9.png").status_code == 404
    client.force_login(django_user_model.objects.create(username="fremd@social.example"))
    assert client.get(preview).status_code == 404
    client.logout()

    version = publishing.publish(version)
    sizes = {"image.png": (1600, 900), "card.png": (1200, 630), "thumb.webp": (400, 225)}
    for file, size in sizes.items():
        response = client.get(image_url(version, file))
        assert Image.open(io.BytesIO(response.content)).size == size
        assert (
            client.get(image_url(version, file), headers={"If-None-Match": response["ETag"]}).status_code
            == 304
        )
    publishing.withdraw(version.talk)
    assert {client.get(image_url(version, file)).status_code for file in sizes} == {410}


def test_thumbnail_of_older_versions(client, owner, store):
    version = imported(client, owner)
    storage.delete([storage.thumb_name(version, 1)])
    assert client.get(image_url(version, "thumb.webp")).content[8:12] == b"WEBP"
    assert storage.read(storage.thumb_name(version, 1))[8:12] == b"WEBP"


def test_missing_file_is_not_an_outage(client, owner, store):
    version = imported(client, owner)
    storage.delete([storage.image_name(version, 1)])
    assert client.get(image_url(version)).status_code == 404
    assert client.get(image_url(version, position=2)).status_code == 200


def test_large_original(store):
    content = os.urandom(20 * 1024 * 1024)
    storage.save("a/b/source.pdf", io.BytesIO(content))
    with storage.opened("a/b/source.pdf") as file:
        assert file.read() == content


def test_check_storage(store, capsys):
    call_command("check_storage")
    assert store in capsys.readouterr().out
    assert not [p for p in django_settings.FILES_DIR.rglob("*") if p.is_file()]


def test_local_files_are_private_and_replaced_as_a_whole():
    storage.save("a/b/slide-001.png", b"old")
    path = django_settings.FILES_DIR / "a/b/slide-001.png"
    with path.open("rb") as reader:
        storage.save("a/b/slide-001.png", b"new")
        assert reader.read() == b"old"
    assert path.read_bytes() == b"new"
    assert path.stat().st_mode & 0o777 == 0o600
    assert [p.name for p in path.parent.iterdir()] == ["slide-001.png"]


# --- upload and import ---


@pytest.mark.parametrize("existing", [False, True])
def test_upload_that_cannot_be_saved_leaves_nothing(client, owner, monkeypatch, existing):
    talk = imported(client, owner).talk if existing else None

    def full(version, chunks):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(storage, "accept", full)
    before = (Talk.objects.count(), Version.objects.count())
    response = upload(client, owner, f"/p/{talk.pk}/verwalten/" if existing else "/hochladen/")
    assert response.status_code == 400 and "nicht gespeichert" in response.json()["error"]
    assert (Talk.objects.count(), Version.objects.count()) == before


def test_interrupted_upload_leaves_no_file():
    def chunks():
        yield b"%PDF-"
        raise OSError(28, "No space left on device")

    version = Version(talk=Talk())
    with pytest.raises(OSError):
        storage.accept(version, chunks())
    assert not storage.incoming_path(version).exists()


def test_waiting_upload_is_private(client, owner):
    upload(client, owner)
    assert storage.incoming_path(Version.objects.get()).stat().st_mode & 0o777 == 0o600


def test_worker_removes_uploads_without_version(client, owner):
    upload(client, owner)
    waiting = storage.incoming_path(Version.objects.get())
    stale, recent = waiting.with_name("stale"), waiting.with_name("recent")
    for path in (stale, recent):
        path.write_bytes(b"x")
    for path in (stale, waiting):
        os.utime(path, (0, 0))
    storage.remove_stale_uploads(Version.objects.values_list("pk", flat=True))
    assert waiting.exists() and recent.exists() and not stale.exists()


def test_upload_does_not_need_the_s3_store(client, owner, s3_in_use):
    s3_in_use.down = True
    assert upload(client, owner).status_code == 200
    assert not s3_in_use.requests


def test_worker_removes_stale_uploads_while_running(client, owner, monkeypatch):
    from apps.talks.management.commands import run_imports

    upload(client, owner)
    stale = storage.incoming_path(Version.objects.get()).with_name("stale")

    def idle(seconds):
        if stale.exists():
            raise KeyboardInterrupt  # not cleaned up in this round
        if idle.seen:
            raise KeyboardInterrupt
        stale.write_bytes(b"x")
        os.utime(stale, (0, 0))
        idle.seen = True

    idle.seen = False
    monkeypatch.setattr(run_imports, "CLEANUP_SECONDS", -1)
    monkeypatch.setattr(run_imports.signal, "signal", lambda *args: None)
    monkeypatch.setattr(run_imports.time, "sleep", idle)
    call_command("run_imports")
    assert idle.seen and not stale.exists()


def test_short_outage_does_not_stop_the_import(client, owner, s3_in_use):
    upload(client, owner)
    s3_in_use.fail_next = 5  # more than one call of the store survives by itself
    assert importer.run_pending()
    version = Version.objects.get()
    assert version.state == Version.State.READY, version.error


def test_time_for_the_store_does_not_count_for_the_import(client, owner, monkeypatch):
    upload(client, owner)
    clock = [0.0]
    save = storage.save

    def slow_save(*args):
        clock[0] += importer.TOTAL_TIMEOUT
        save(*args)

    monkeypatch.setattr(storage, "save", slow_save)
    monkeypatch.setattr(importer.time, "monotonic", lambda: clock[0])
    importer.run_pending()
    version = Version.objects.get()
    assert version.state == Version.State.READY, version.error


def test_outage_during_import_ends_as_failed(client, owner, s3_in_use, monkeypatch):
    upload(client, owner)
    render = importer._render_page

    def render_then_fail(work, page):
        s3_in_use.down = page == 2
        return render(work, page)

    monkeypatch.setattr(importer, "_render_page", render_then_fail)
    call_command("run_imports", "--once")
    version = Version.objects.get()
    assert version.state == Version.State.FAILED and "Dateispeicher" in version.error
    assert not version.slides.exists()
    # The worker neither dies nor tries the same import again.
    s3_in_use.down = False
    s3_in_use.requests.clear()
    call_command("run_imports", "--once")
    assert not s3_in_use.requests


def test_failed_import_removes_its_slides(client, owner, store, monkeypatch):
    upload(client, owner)
    render = importer._render_page

    def broken(work, page):
        if page == 2:
            raise importer.sandbox.SandboxError
        return render(work, page)

    monkeypatch.setattr(importer, "_render_page", broken)
    importer.run_pending()
    version = Version.objects.get()
    assert version.state == Version.State.FAILED
    with pytest.raises(FileNotFoundError):
        storage.read(storage.image_name(version, 1))


def test_restarted_worker_repeats_the_import(client, owner, store, monkeypatch):
    upload(client, owner)
    render = importer._render_page

    def killed(work, page):
        if page == 2:
            raise SystemExit
        return render(work, page)

    monkeypatch.setattr(importer, "_render_page", killed)
    with pytest.raises(SystemExit):
        importer.run_pending()
    version = Version.objects.get()
    assert storage.import_progress(version) == (1, 2)
    monkeypatch.setattr(importer, "_render_page", render)
    call_command("run_imports", "--once")
    version.refresh_from_db()
    assert version.state == Version.State.READY and version.slides.count() == 2


# --- outage while people read ---


def test_outage_while_reading(client, owner, s3_in_use, caplog):
    version = imported(client, owner)
    s3_in_use.down = True
    response = client.get(image_url(version))
    assert response.status_code == 503 and response["Cache-Control"] == "no-store"
    assert "ETag" not in response
    assert client.get(f"/p/{version.talk_id}/v/1/s/1/").status_code == 200
    for _ in range(storage.guard.FAILURES - 1):
        assert client.get(image_url(version)).status_code == 503
    s3_in_use.requests.clear()
    assert client.get(image_url(version, "card.png")).status_code == 503
    assert client.get("/health/").status_code == 200
    assert not s3_in_use.requests  # refused at once
    assert SECRET not in caplog.text

    s3_in_use.down = False
    storage.guard.paused_until = 0
    assert client.get(image_url(version)).status_code == 200


def test_single_failures_do_not_pause_other_images(client, owner, s3_in_use):
    version = imported(client, owner)
    for _ in range(storage.guard.FAILURES + 1):
        s3_in_use.fail_next = 2  # both attempts of one request
        assert client.get(image_url(version)).status_code == 503
        assert client.get(image_url(version, position=2)).status_code == 200


def test_after_the_pause_one_failure_is_enough(client, owner, s3_in_use):
    version = imported(client, owner)
    s3_in_use.down = True
    for _ in range(storage.guard.FAILURES):
        client.get(image_url(version))
    storage.guard.paused_until = 0
    assert client.get(image_url(version)).status_code == 503
    s3_in_use.requests.clear()
    assert client.get(image_url(version)).status_code == 503
    assert not s3_in_use.requests


def test_hanging_store_does_not_occupy_the_app(client, owner, s3_in_use, monkeypatch):
    version = imported(client, owner)
    monkeypatch.setattr(storage.guard, "WAIT_SECONDS", 0.2)
    s3_in_use.release.clear()
    name = storage.image_name(version, 1)

    def request():
        try:
            storage.read(name)
        except storage.StorageUnavailable:
            pass

    hanging = [threading.Thread(target=request) for _ in range(storage.guard.SLOTS)]
    s3_in_use.requests.clear()
    for thread in hanging:
        thread.start()
    while len(s3_in_use.requests) < len(hanging):
        time.sleep(0.01)
    started = time.monotonic()
    assert [client.get(image_url(version)).status_code for _ in range(20)] == [503] * 20
    assert client.get("/health/").status_code == 200
    assert time.monotonic() - started < 2
    s3_in_use.release.set()
    for thread in hanging:
        thread.join(10)


def test_outage_while_posting_a_slide(client, owner, s3_in_use, monkeypatch):
    version = imported(client, owner)
    talk = version.talk
    talk.status_base, talk.status_id = "https://social.example", "1"
    talk.save()
    client.force_login(owner)
    session = client.session
    session["identity"] = {"acct": owner.username, "base": "https://social.example", "url": "", "name": "Lea"}
    session.save()
    monkeypatch.setattr("apps.talks.access.action_token", lambda request, need: "token")
    s3_in_use.down = True
    response = client.post(f"/p/{talk.pk}/v/1/s/1/als-bild/", follow=True)
    assert response.status_code == 200
    assert "Das Bild konnte nicht gelesen werden." in response.content.decode()
    assert not SlidePost.objects.exists()


# --- commands for operators ---


def test_check_storage_finds_problems(s3, capsys):
    s3.public = True
    with pytest.raises(CommandError, match="public"):
        call_command("check_storage", "--store", "s3")
    s3.public = False
    # An outage during the anonymous request must not count as private.
    s3.anonymous_status = 503
    with pytest.raises(CommandError, match="failed"):
        call_command("check_storage", "--store", "s3")
    assert "refused" not in capsys.readouterr().out and not s3.objects
    s3.anonymous_status = 403
    s3.corrupt = True
    with pytest.raises(CommandError, match="different"):
        call_command("check_storage", "--store", "s3")
    assert not s3.objects
    s3.down = True
    with pytest.raises(CommandError) as error:
        call_command("check_storage", "--store", "s3")
    assert SECRET not in str(error.value) + "".join(capsys.readouterr())


def test_wrong_credentials(s3, settings):
    options = settings.STORAGES["s3"]["OPTIONS"] | {"access_key": "GKother"}
    settings.STORAGES = settings.STORAGES | {"s3": settings.STORAGES["s3"] | {"OPTIONS": options}}
    with pytest.raises(CommandError, match="AccessDenied"):
        call_command("check_storage", "--store", "s3")


def test_foreign_aws_credentials_are_ignored(s3, monkeypatch):
    monkeypatch.setenv("AWS_SESSION_TOKEN", "foreign")
    monkeypatch.setenv("AWS_S3_SESSION_PROFILE", "foreign")
    from apps.talks.s3_store import S3Store

    store = S3Store(**django_settings.STORAGES["s3"]["OPTIONS"])
    credentials = store._create_session().get_credentials()
    assert (credentials.access_key, credentials.token) == (KEY_ID, None)


def test_copy_there_and_back(client, owner, s3, settings, capsys):
    version = imported(client, owner)
    storage.delete([storage.thumb_name(version, 2)])  # optional
    call_command("copy_files", "--from", "local", "--to", "s3")
    assert "6 copied, 0 present, 0 missing" in capsys.readouterr().out
    assert all(key.startswith("instanz/") for key in s3.objects)

    # A damaged copy of the same size is found and replaced.
    key = "instanz/" + storage.image_name(version, 1)
    s3.objects[key] = b"\0" * len(s3.objects[key])
    call_command("copy_files", "--from", "local", "--to", "s3")
    assert "1 copied, 5 present, 0 missing" in capsys.readouterr().out

    settings.FILES_STORAGE = "s3"
    assert client.get(image_url(version)).status_code == 200
    imported(client, owner)  # exists only in the new store
    call_command("copy_files", "--from", "local", "--to", "s3")
    assert "0 missing" in capsys.readouterr().out

    call_command("copy_files", "--from", "s3", "--to", "local")
    settings.FILES_STORAGE = "local"
    assert {client.get(image_url(v)).status_code for v in Version.objects.all()} == {200}


def test_copy_reports_damage_and_missing_files(client, owner, s3):
    version = imported(client, owner)
    s3.corrupt = True
    with pytest.raises(CommandError, match="differs"):
        call_command("copy_files", "--from", "local", "--to", "s3")
    assert not s3.objects
    s3.corrupt = False
    storage.delete([storage.card_name(version, 1)])
    with pytest.raises(CommandError, match="1 files are missing"):
        call_command("copy_files", "--from", "local", "--to", "s3")
    assert len(s3.objects) == 6


# --- settings ---


def load_settings(tmp_path, **changes):
    secret = tmp_path / "secret"
    secret.write_text(SECRET)
    values = {
        "FILES_STORAGE": "s3",
        "S3_ENDPOINT_URL": "https://s3.example.org",
        "S3_REGION": "garage",
        "S3_BUCKET": BUCKET,
        "S3_ACCESS_KEY_ID": KEY_ID,
        "S3_SECRET_ACCESS_KEY_FILE": str(secret),
        "S3_PREFIX": "/instanz/",
        "STATE_DIR": str(tmp_path / "state"),
        "ACTION_TOKEN_DIR": str(tmp_path / "tokens"),
        "PATH": os.environ["PATH"],
    } | changes
    code = "import json; from config import settings as s; print(json.dumps(s.STORAGES.get('s3')))"
    return subprocess.run(
        [sys.executable, "-c", code],
        env={name: value for name, value in values.items() if value is not None},
        cwd=django_settings.BASE_DIR,
        capture_output=True,
        text=True,
    )


def test_settings(tmp_path):
    pytest.importorskip("storages")
    options = json.loads(load_settings(tmp_path).stdout)["OPTIONS"]
    assert options["location"] == "instanz" and options["addressing_style"] == "path"
    local = load_settings(tmp_path, FILES_STORAGE=None, S3_BUCKET=None, S3_ENDPOINT_URL=None)
    assert local.stdout.strip() == "null"


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"FILES_STORAGE": "ftp"}, "FILES_STORAGE"),
        ({"S3_BUCKET": ""}, "S3_BUCKET"),
        ({"S3_REGION": None}, "S3_REGION"),
        ({"S3_ACCESS_KEY_ID": None}, "S3_ACCESS_KEY_ID"),
        ({"S3_SECRET_ACCESS_KEY_FILE": "/nonexistent"}, "S3_SECRET_ACCESS_KEY_FILE"),
        ({"S3_ENDPOINT_URL": "s3.example.org"}, "S3_ENDPOINT_URL"),
        ({"S3_ADDRESSING_STYLE": "auto"}, "S3_ADDRESSING_STYLE"),
        (
            {
                "APP_ENV": "production",
                "PUBLIC_ORIGIN": "https://slides.example.org",
                "DJANGO_SECRET_KEY": "x",
                "S3_ENDPOINT_URL": "http://s3.example.org",
            },
            "S3_ENDPOINT_URL",
        ),
    ],
)
def test_invalid_settings_stop_the_start(tmp_path, changes, message):
    result = load_settings(tmp_path, **changes)
    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr and message in result.stderr.splitlines()[-1]
    assert SECRET not in result.stderr
