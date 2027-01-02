"""A video of the whole talk opens the side column with its preview; nothing is loaded from elsewhere."""

import pytest

from apps.fedi import http
from apps.fedi.errors import FediError
from apps.talks import videos
from apps.talks.models import MaterialOffer

from .test_pages import files, html, owner, talk  # noqa: F401  (fixtures)

LINK = "https://fair.tube/w/oyuXhUk1XjLrWwdfAegR5p"
pytestmark = pytest.mark.django_db

JPEG = b"\xff\xd8\xff" + b"0" * 10


@pytest.fixture(autouse=True)
def state(settings, tmp_path):
    settings.STATE_DIR = tmp_path


@pytest.fixture
def platform(monkeypatch):
    asked = []

    def request(method, url, **kwargs):
        asked.append(url)
        answer = b'{"title": "Zukunft <b>", "thumbnail_url": "/thumb.jpg"}'
        return http.Response(200, JPEG if url.endswith("/thumb.jpg") else answer)

    monkeypatch.setattr(http, "request", request)
    return asked


def link(talk, address=LINK, slide=None, state=MaterialOffer.State.ACCEPTED):  # noqa: F811
    return MaterialOffer.objects.create(
        talk=talk, slide=slide, link=address, state=state,
        sender_acct="jo@other.example", sender_url="https://other.example/@jo",
    )  # fmt: skip


@pytest.mark.parametrize(
    "address, embed",
    [
        (LINK, "https://fair.tube/videos/embed/oyuXhUk1XjLrWwdfAegR5p?autoplay=1"),
        (
            LINK + "?start=12m43s",
            "https://fair.tube/videos/embed/oyuXhUk1XjLrWwdfAegR5p?autoplay=1&start=763",
        ),
        (
            "https://youtu.be/dQw4w9WgXcQ?t=43",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1&start=43",
        ),
        (
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1",
        ),
        ("https://vimeo.com/76979871", "https://player.vimeo.com/video/76979871?autoplay=1"),
        ("https://vimeo.com/76979871#t=1m2s", "https://player.vimeo.com/video/76979871?autoplay=1#t=62s"),
        ("https://media.ccc.de/v/38c3-hello", "https://media.ccc.de/v/38c3-hello/oembed"),
        ("https://example.org/w/about", None),
        ("https://youtube.com/@channel", None),
        ("http://youtu.be/dQw4w9WgXcQ", None),
        ("https://evil.example;script-src/w/oyuXhUk1XjLrWwdfAegR5p", None),
    ],
)
def test_recognize(address, embed):
    source = videos.recognize(address)
    assert (source and source.embed) == embed


def test_sender_is_shown_as_an_account(client, talk, platform):  # noqa: F811
    link(talk)
    videos.refresh_one()
    page = html(client.get(f"/p/{talk.pk}/"))
    assert 'class="videos"' in page
    assert 'href="https://other.example/@jo" data-person="@jo@other.example"' in page


def test_talk_video_is_previewed_first(client, talk, platform):  # noqa: F811
    offer = link(talk)
    page = f"/p/{talk.pk}/v/1/s/1/"
    before = client.get(page)
    assert "data-embed" not in html(before) and "frame-src" not in before["Content-Security-Policy"]

    assert videos.refresh_one() and not videos.refresh_one()
    assert len(platform) == 2
    response = client.get(page)
    text = html(response)
    assert response["Content-Security-Policy"].endswith("; frame-src https://fair.tube")
    assert text.index('id="material"') < text.index('id="text"')
    assert "Zukunft &lt;b&gt;" in text and "<iframe" not in text
    picture = client.get(f"/vorschlag/{offer.pk}/vorschau/")
    assert picture["Content-Type"] == "image/jpeg" and b"".join(picture.streaming_content) == JPEG

    offer.delete()
    videos.refresh_one()
    assert not list((videos.settings.STATE_DIR / "videos").iterdir())


def test_slide_and_pending_offers_stay_links(client, talk, platform):  # noqa: F811
    slide = talk.current.slides.first()
    waiting = link(talk, state=MaterialOffer.State.PENDING)
    link(talk, slide=slide)
    assert not videos.refresh_one() and not platform
    assert client.get(f"/vorschlag/{waiting.pk}/vorschau/").status_code == 404


def test_unreachable_platform_keeps_the_link(client, talk, monkeypatch):  # noqa: F811
    def request(*args, **kwargs):
        raise FediError("down")

    monkeypatch.setattr(http, "request", request)
    link(talk)
    assert videos.refresh_one() and not videos.refresh_one()  # tried again only later
    text = html(client.get(f"/p/{talk.pk}/v/1/s/1/"))
    assert f'href="{LINK}"' in text and "data-embed" not in text
    assert text.index('id="material"') > text.index('id="text"')
