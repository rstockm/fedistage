"""Account in the header: sign-in button, round picture or initials, menu."""

# ruff: noqa: F811 - fixtures imported from the other tests

import pytest

from apps.fedi import http
from apps.fedi.errors import FediError
from apps.talks.avatar import initials
from tests.test_pages import files, html  # noqa: F401 - fixtures
from tests.test_session import connect, fedi, fedi_settings  # noqa: F401 - fixtures

pytestmark = pytest.mark.django_db

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 10


@pytest.mark.parametrize(
    ("name", "expected"),
    [("Ralf Stockmann", "RS"), ("Lea", "L"), ("ada von der Heide", "AH"), (":blobcat: 🦊", "S"), ("", "S")],
)
def test_initials(name, expected):
    assert initials({"name": name, "acct": "sam@social.example"}) == expected


def test_signed_out_header_has_login_button(client):
    page = html(client.get("/"))
    assert 'href="/login/?next=/">' in page and ">Anmelden</span></a>" in page
    assert "usermenu" not in page
    assert 'href="/login/">' in html(client.get("/login/"))


def test_without_picture_initials(client, fedi):
    home = fedi.add_server(accounts=["sam"])
    connect(client, home)
    page = html(client.get("/"))
    assert 'class="usermenu"' in page and ">S</span>" in page
    assert f"@{home.handle('sam')}" in page and 'action="/logout/"' in page
    assert "/konto/avatar/" not in page and ">Anmelden</span></a>" not in page
    assert client.get("/konto/avatar/").status_code == 404


def test_picture_is_passed_through(client, fedi, monkeypatch):
    home = fedi.add_server(accounts=["sam"])
    home.avatar = f"{home.base}/avatars/sam.png"
    connect(client, home)
    assert 'src="/konto/avatar/?v=' in html(client.get("/"))

    asked = []

    def fetch(method, url, **kwargs):
        asked.append(url)
        return http.Response(200, PNG)

    monkeypatch.setattr(http, "request", fetch)
    response = client.get("/konto/avatar/", {"url": "https://elsewhere.example/x.png"})
    assert response.content == PNG and response["Content-Type"] == "image/png"
    assert "private" in response["Cache-Control"]
    assert asked == [home.avatar]


@pytest.mark.parametrize("answer", [b"<svg onload=alert(1)>", FediError("weg")])
def test_unusable_picture_is_not_delivered(client, fedi, monkeypatch, answer):
    home = fedi.add_server(accounts=["sam"])
    home.avatar = f"{home.base}/avatars/sam.svg"
    connect(client, home)

    def fetch(method, url, **kwargs):
        if isinstance(answer, FediError):
            raise answer
        return http.Response(200, answer)

    monkeypatch.setattr(http, "request", fetch)
    assert client.get("/konto/avatar/").status_code == 404


def test_signed_out_has_no_picture(client):
    assert client.get("/konto/avatar/").status_code == 404
