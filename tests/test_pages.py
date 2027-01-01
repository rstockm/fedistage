"""The pages render from ORM data and keep the public promises."""

import gzip
import io
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.talks import conversations, publishing, storage, vectors
from apps.talks.models import MaterialOffer, Slide, Talk, Version

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def files(settings, tmp_path):
    settings.FILES_DIR = tmp_path / "files"


@pytest.fixture
def owner():
    return get_user_model().objects.create(username="lea@social.example")


def make_version(talk, title="Licht über dem Hackspace", texts=("Titel", "Polarlicht am Dach"), publish=True):
    version = Version.objects.create(
        talk=talk, title=title, license="by-4.0", source_name="a.pdf", state=Version.State.READY
    )
    storage.version_dir(version).mkdir(parents=True)
    for position, text in enumerate(texts, start=1):
        Slide.objects.create(version=version, position=position, text=text)
        Image.new("RGB", (16, 9)).save(storage.image_path(version, position))
        Image.new("RGB", (1200, 630)).save(storage.card_path(version, position))
    return publishing.publish(version) if publish else version


@pytest.fixture
def talk(owner):
    talk = Talk.objects.create(owner=owner)
    make_version(talk)
    talk.refresh_from_db()
    return talk


def announce(talk):
    talk.status_base, talk.status_id = "https://social.example", "1"
    talk.status_uri = talk.status_url = "https://social.example/@lea/1"
    talk.save()


def html(response, status=200):
    assert response.status_code == status
    return response.content.decode()


def test_player_has_open_graph_data(client, talk, settings):
    page = html(client.get(f"/p/{talk.pk}/v/1/s/2/"))
    url = f"{settings.PUBLIC_ORIGIN}/p/{talk.pk}/v/1/s/2/"
    assert f'<meta property="og:url" content="{url}">' in page
    assert f'<meta property="og:image" content="{url}card.png">' in page
    assert f'<link rel="canonical" href="{url}">' in page
    assert 'content="summary_large_image"' in page
    assert "Folie 2 von 2" in page and "Fassung 1" in page
    assert '<script id="reel" type="application/json">' in page
    assert "Polarlicht am Dach" in page
    assert f'href="/p/{talk.pk}/v/1/s/1/"' in page
    assert "noch nicht im Fediverse angekündigt" in page
    assert " style=" not in page


def test_old_version_link_survives_a_new_version(client, talk):
    make_version(talk, texts=("Titel", "Neu", "Polarlicht"))
    old = html(client.get(f"/p/{talk.pk}/v/1/s/2/"))
    assert "Polarlicht am Dach" in old
    assert "Du siehst eine ältere Fassung." in old
    assert "Folie 1 von 3" in html(client.get(f"/p/{talk.pk}/"))


def test_search_and_listings(client, talk):
    assert f"/p/{talk.pk}/v/1/s/2/card.png" in html(client.get("/", {"q": "Polarlicht"}))
    assert "Nichts gefunden" in html(client.get("/", {"q": "Unsinn"}))
    assert "Licht über dem Hackspace" in html(client.get("/"))
    assert "Licht über dem Hackspace" in html(client.get("/u/lea@social.example/"))
    html(client.get("/u/niemand/"), 404)


def test_withdrawn_talk_is_gone(client, talk):
    publishing.withdraw(talk)
    for path in (f"/p/{talk.pk}/", f"/p/{talk.pk}/v/1/s/2/"):
        assert "Vortrag zurückgezogen" in html(client.get(path), 410)
    assert client.get(f"/p/{talk.pk}/v/1/s/2/card.png").status_code == 410


def test_draft_is_private(client, owner):
    version = make_version(Talk.objects.create(owner=owner), publish=False)
    path = f"/entwurf/{version.pk}/"
    assert client.get(path).status_code == 302
    client.force_login(get_user_model().objects.create(username="sam@other.example"))
    assert client.get(path).status_code == 404
    assert client.get(f"{path}bild/1.png").status_code == 404
    client.force_login(owner)
    page = html(client.get(path))
    assert 'name="alt-2"' in page and 'name="rights"' in page and 'name="publish"' in page
    Version.objects.filter(pk=version.pk).update(state=Version.State.PROCESSING)
    assert f'data-poll="{path}status/"' in html(client.get(path))
    Version.objects.filter(pk=version.pk).update(state=Version.State.FAILED, error="Kaputt.")
    assert "Kaputt." in html(client.get(path))


def test_owner_pages(client, owner, talk):
    MaterialOffer.objects.create(
        talk=talk, sender_acct="robin@video.example", sender_url="https://video.example/@robin",
        link="https://video.example/w/1",
    )  # fmt: skip
    client.force_login(owner)
    assert "robin@video.example" in html(client.get("/meine/"))
    page = html(client.get(f"/p/{talk.pk}/verwalten/"))
    assert 'value="accept"' in page and 'name="withdraw"' in page and 'name="confirm"' in page
    assert 'name="text"' in page
    assert 'name="file"' in html(client.get("/hochladen/"))
    client.force_login(get_user_model().objects.create(username="neu@other.example"))
    assert "Ersten Vortrag hochladen" in html(client.get("/meine/"))


def test_login_explains_the_requested_right(client):
    page = html(client.get("/login/", {"need": "image", "next": "/meine/"}))
    assert 'name="account"' in page and 'value="image"' in page
    assert "Bilder hochladen" in page
    assert "bleibt bei deinem Server" in page
    assert "https://jointhefediverse.net/join?lang=de-DE" in page


def test_conversation(client, talk, monkeypatch):
    announce(talk)
    reply = SimpleNamespace(
        uri="https://other.example/s/2", url="https://other.example/@sam/2", acct="sam@other.example",
        name="Sam", author_url="https://other.example/@sam", text="Sichtbar?\n<b>x</b>", spoiler="",
        created_at=datetime(2026, 1, 1, tzinfo=UTC), favourites=3, boosts=None, depth=1,
        parent_uri=talk.status_uri, parent_acct="lea@social.example", image_alt="", avatar="https://other.example/sam.png",
    )  # fmt: skip
    root = SimpleNamespace(acct="lea@social.example", uri=talk.status_uri, favourites=7, boosts=2)
    thread = SimpleNamespace(root=root, replies=[reply])
    monkeypatch.setattr(conversations, "load", lambda talk: (thread, False))

    player = html(client.get(f"/p/{talk.pk}/v/1/s/1/?an={reply.uri}"))
    assert "gespraech/?an=https%3A%2F%2Fother.example%2Fs%2F2" in player
    assert 'value="like"' in player and 'value="boost"' in player

    path = f"/p/{talk.pk}/v/1/s/1/gespraech/"
    fragment = html(client.get(path, {"an": reply.uri}, headers={"X-Fragment": "1"}))
    assert "<html" not in fragment
    assert '<img src="/avatar/?ref=' in fragment and "other.example/sam.png" not in fragment
    assert "Antwort an @lea@social.example" in fragment
    assert "&lt;b&gt;x&lt;/b&gt;" in fragment
    assert f'name="parent" value="{reply.uri}"' in fragment
    assert "@sam@other.example" in fragment
    # Every slide and old links with ?alle=1 show the same, whole conversation.
    for position, query in ((1, {}), (2, {}), (2, {"alle": "1"})):
        page = html(client.get(f"/p/{talk.pk}/v/1/s/{position}/gespraech/", query))
        assert "other.example/@sam/2" in page and 'class="toggle"' not in page

    monkeypatch.setattr(conversations, "load", lambda talk: (None, True))
    failed = html(client.get(path, headers={"X-Fragment": "1"}))
    assert talk.status_url in failed and 'name="text"' in failed


def test_english_interface(client, talk):
    english = {"Accept-Language": "en"}
    page = html(client.get(f"/p/{talk.pk}/v/1/s/2/", headers=english))
    assert '<html lang="en">' in page
    assert "Slide 2 of 2" in page and "Version 1" in page
    assert "Suggest material" in page
    home = html(client.get("/", headers=english))
    assert "Sign in" in home and "Upload" not in home
    client.force_login(talk.owner)
    assert "Upload new talk" in html(client.get("/", headers=english))


def test_footer_links(client, settings):
    settings.SOURCE_URL = "https://code.example/fork"
    settings.IMPRINT_URL = settings.PRIVACY_URL = settings.ACCESSIBILITY_URL = ""
    page = html(client.get("/"))
    assert '<a href="https://code.example/fork">Quelltext</a>' in page
    assert "Impressum" not in page
    settings.IMPRINT_URL = "https://legal.example/impressum"
    assert '<a href="https://legal.example/impressum">Impressum</a>' in html(client.get("/"))


def test_overview_offers_all_slides(client, talk):
    page = html(client.get("/"))
    assert f'href="/p/{talk.pk}/v/1/folien/"' in page and "2 Folien" in page

    fragment = html(client.get(f"/p/{talk.pk}/v/1/folien/", headers={"X-Fragment": "1"}))
    assert "<html" not in fragment
    for position in (1, 2):
        assert f'href="/p/{talk.pk}/v/1/s/{position}/"' in fragment
        assert f'src="/p/{talk.pk}/v/1/s/{position}/thumb.webp"' in fragment
    assert "<html" in html(client.get(f"/p/{talk.pk}/v/1/folien/"))

    thumb = client.get(f"/p/{talk.pk}/v/1/s/2/thumb.webp")
    assert thumb["Content-Type"] == "image/webp"
    assert b"".join(thumb.streaming_content)[8:12] == b"WEBP"

    talk.withdrawn_at = datetime.now(UTC)
    talk.save()
    assert client.get(f"/p/{talk.pk}/v/1/folien/").status_code == 410
    assert client.get(f"/p/{talk.pk}/v/1/s/2/thumb.webp").status_code == 410


def test_draft_status_reports_import_progress(client, talk, owner):
    version = make_version(talk, texts=("Eins", "Zwei"), publish=False)
    url = f"/entwurf/{version.pk}/status/"
    client.force_login(owner)
    assert client.get(url).json() == {"state": "ready"}
    Version.objects.filter(pk=version.pk).update(state=Version.State.PROCESSING)
    assert client.get(url).json() == {"state": "processing"}
    storage.total_path(version).write_text("8")
    assert client.get(url).json() == {"state": "processing", "done": 2, "total": 8}


def test_scripted_upload_answers_with_json(client, talk, owner):
    client.force_login(owner)
    for url in ("/hochladen/", f"/p/{talk.pk}/verwalten/"):
        script = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
        response = client.post(url, {"file": SimpleUploadedFile("a.pdf", b"%PDF-")}, **script)
        version = Version.objects.get(state=Version.State.QUEUED)
        assert response.json() == {"next": f"/entwurf/{version.pk}/"}
        version.delete()
        response = client.post(url, {"file": SimpleUploadedFile("a.exe", b"MZ")}, **script)
        assert response.status_code == 400
        assert "PPTX" in response.json()["error"]
        assert response.json()["error"] not in html(client.get("/hochladen/"))


def test_keynote_draft_offers_a_pdf_for_the_same_talk(client, owner):
    client.force_login(owner)
    upload = SimpleUploadedFile("talk.key", b"PK")
    response = client.post(reverse("upload"), {"file": upload, "title": "Licht"})
    version = Version.objects.get()
    assert response.status_code == 302 and version.source_name == "talk.key"
    Version.objects.update(state=Version.State.READY)

    page = html(client.get(reverse("draft", args=[version.pk])))
    assert "nur angenähert" in page and 'accept=".pdf"' in page
    pdf = SimpleUploadedFile("talk.pdf", b"%PDF-")
    client.post(reverse("manage", args=[version.talk_id]), {"file": pdf, "title": "Licht"})
    assert list(Version.objects.values_list("talk_id", flat=True)) == [version.talk_id] * 2


def test_first_step_asks_only_for_the_file(client, owner):
    client.force_login(owner)
    page = html(client.get("/hochladen/"))
    assert 'name="file"' in page and 'name="title"' not in page and 'id="language"' not in page
    client.post("/hochladen/", {"file": SimpleUploadedFile("licht-im-hof.pdf", b"%PDF-")})
    version = Version.objects.get()
    assert (version.title, version.language) == ("licht im hof", "de")


def test_new_version_keeps_title_language_and_details(client, talk, owner):
    Version.objects.filter(pk=talk.current_id).update(language="en")
    Talk.objects.filter(pk=talk.pk).update(event="Chaos Camp")
    client.force_login(owner)
    client.post(f"/p/{talk.pk}/verwalten/", {"file": SimpleUploadedFile("neu.pdf", b"%PDF-")})
    version = Version.objects.get(state=Version.State.QUEUED)
    assert (version.title, version.language) == (talk.current.title, "en")
    assert Talk.objects.get(pk=talk.pk).event == "Chaos Camp"


@pytest.mark.parametrize("language", ["en", "de"])
def test_language_is_chosen_in_the_preview(client, owner, language):
    talk = Talk.objects.create(owner=owner)
    version = make_version(talk, publish=False)
    client.force_login(owner)
    url = f"/entwurf/{version.pk}/"
    assert 'id="language"' in html(client.get(url))
    post = {"title": "Licht", "language": language, "publish": "1", "rights": "1", "license": "by-4.0"}
    post |= dict.fromkeys(("day", "month", "year", "event", "description", "tags"), "")
    assert client.post(url, post).status_code == 302
    version.refresh_from_db()
    assert (version.language, version.state) == (language, Version.State.PUBLISHED)


def test_events_and_tags_are_offered_without_other_peoples_drafts(client, talk, owner):
    Talk.objects.filter(pk=talk.pk).update(event="Chaos Camp", tags="Licht, Nacht")
    other = get_user_model().objects.create(username="sam@social.example")
    Talk.objects.create(owner=other, event="Geheimtreffen", tags="geheim")
    viewer = get_user_model().objects.create(username="jo@social.example")
    version = make_version(Talk.objects.create(owner=viewer, tags="Nacht"), publish=False)
    client.force_login(viewer)
    page = client.get(f"/entwurf/{version.pk}/")
    assert page.context["details"]["events"] == [("Chaos Camp", 1)]
    assert page.context["details"]["tag_options"] == [("Nacht", 2), ("Licht", 1)]
    assert "Geheimtreffen" not in html(page)


def test_processing_draft_has_a_place_for_the_newest_slide(client, owner):
    version = make_version(Talk.objects.create(owner=owner), publish=False)
    Version.objects.filter(pk=version.pk).update(state=Version.State.PROCESSING)
    client.force_login(owner)
    page = html(client.get(f"/entwurf/{version.pk}/"))
    assert f'data-image="/entwurf/{version.pk}/bild/0.png"' in page and "pile-view" in page


def add_vectors(version, positions=(1, 2)):
    for position in positions:
        storage.vector_path(version, position).write_bytes(gzip.compress(b"<svg/>"))


def test_player_shows_vector_graphics_where_they_exist(client, talk):
    add_vectors(talk.current, [2])
    assert "/s/1/image.webp" in html(client.get(f"/p/{talk.pk}/v/1/s/1/"))
    page = html(client.get(f"/p/{talk.pk}/v/1/s/2/"))
    assert "/s/2/image.svg" in page and "/s/2/card.png" in page
    response = client.get(f"/p/{talk.pk}/v/1/s/2/image.svg")
    assert (response["Content-Type"], response["Content-Encoding"]) == ("image/svg+xml", "gzip")
    assert response["Content-Security-Policy"].startswith("sandbox; default-src 'none'")
    assert response["X-Content-Type-Options"] == "nosniff"
    assert gzip.decompress(b"".join(response.streaming_content)) == b"<svg/>"
    cached = {"If-None-Match": response["ETag"]}
    unchanged = client.get(f"/p/{talk.pk}/v/1/s/2/image.svg", headers=cached)
    assert unchanged.status_code == 304
    assert unchanged["Content-Security-Policy"] == response["Content-Security-Policy"]
    vectors.remove(talk.current)
    assert client.get(f"/p/{talk.pk}/v/1/s/2/image.svg", headers=cached).status_code == 404
    publishing.withdraw(talk)
    assert client.get(f"/p/{talk.pk}/v/1/s/2/image.svg").status_code == 410


def test_player_gets_a_light_picture_and_others_the_png(client, talk):
    Image.effect_noise((320, 180), 60).convert("RGB").save(storage.image_path(talk.current, 1))
    png = storage.image_path(talk.current, 1).read_bytes()
    response = client.get(f"/p/{talk.pk}/v/1/s/1/image.webp")
    picture = b"".join(response.streaming_content)
    assert response["Content-Type"] == "image/webp" and len(picture) < len(png)
    with Image.open(io.BytesIO(picture), formats=["WEBP"]) as image:
        assert image.size == (320, 180)
    assert b"".join(client.get(f"/p/{talk.pk}/v/1/s/1/image.png").streaming_content) == png
    publishing.withdraw(talk)
    assert client.get(f"/p/{talk.pk}/v/1/s/1/image.webp").status_code == 410


def test_owner_switches_between_vector_graphics_and_pictures(client, talk, owner):
    url = f"/p/{talk.pk}/verwalten/"
    client.force_login(get_user_model().objects.create(username="sam@social.example"))
    assert client.post(url, {"sharpness": "vector"}).status_code == 404
    client.force_login(owner)
    assert "Als Vektorgrafik zeigen" in html(client.get(url))
    client.post(url, {"sharpness": "vector"})
    assert vectors.requested(talk.current)
    assert "entstehen gerade" in html(client.get(url))
    add_vectors(talk.current)
    client.post(url, {"sharpness": "pictures"})
    assert not vectors.requested(talk.current) and not vectors.exist(talk.current)


def test_draft_with_pictures_only(client, owner):
    version = make_version(Talk.objects.create(owner=owner), publish=False)
    add_vectors(version)
    address = f"/entwurf/{version.pk}/bild/1.svg"
    assert client.get(address).status_code == 302
    client.force_login(owner)
    assert address in html(client.get(f"/entwurf/{version.pk}/"))
    assert client.get(address)["Cache-Control"] == "private, no-store"
    client.post(
        f"/entwurf/{version.pk}/",
        {"title": "T", "pictures_only": "1", "rights": "1", "publish": "1", "license": "by-4.0"},
    )
    version.refresh_from_db()
    assert version.state == Version.State.PUBLISHED and not vectors.exist(version)
    assert not vectors.requested(version)


def test_cancel_processing_discards_the_upload(client, owner, talk):
    client.force_login(owner)
    client.post(reverse("upload"), {"file": SimpleUploadedFile("a.pdf", b"%PDF-")})
    new = Version.objects.get(state=Version.State.QUEUED)
    url = reverse("draft-cancel", args=[new.pk])
    assert f'action="{url}"' in html(client.get(reverse("draft", args=[new.pk])))
    assert client.get(url).status_code == 405

    client.force_login(get_user_model().objects.create(username="sam@other.example"))
    assert client.post(url).status_code == 404
    client.force_login(owner)
    assert client.post(url).url == reverse("mine")
    assert not Talk.objects.filter(pk=new.talk_id).exists()
    assert not storage.version_dir(new).parent.exists()

    # A new version of a public talk: only the draft goes.
    draft = make_version(talk, publish=False)
    assert client.post(reverse("draft-cancel", args=[draft.pk])).url == reverse("manage", args=[talk.pk])
    assert not Version.objects.filter(pk=draft.pk).exists()
    assert not storage.version_dir(draft).exists()
    public = reverse("draft-cancel", args=[talk.current_id])
    assert client.post(public).url == reverse("manage", args=[talk.pk])
    assert storage.image_path(talk.current, 1).exists()


def test_cancel_while_the_file_is_still_being_stored(client, owner, monkeypatch):
    path = storage.source_path

    def cancel_first(version):
        target = path(version)
        Version.objects.filter(pk=version.pk).delete()
        return target

    monkeypatch.setattr(storage, "source_path", cancel_first)
    client.force_login(owner)
    response = client.post(reverse("upload"), {"file": SimpleUploadedFile("a.pdf", b"%PDF-")})
    assert response.status_code == 200 and not Version.objects.exists()
