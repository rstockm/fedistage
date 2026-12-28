"""Profile pictures next to comments."""

import pytest

from apps.fedi import conversation, http
from apps.talks.avatar import comment_ref

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 10
URL = "https://social.example/avatars/sam.png"


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (URL, URL),
        ("https://social.example/avatars/original/missing.png", ""),
        ("http://social.example/a.png", ""),
        ("javascript:alert(1)", ""),
        (None, ""),
    ],
)
def test_avatar_address(given, expected):
    assert conversation.avatar_url({"avatar_static": given}) == expected


def test_signed_picture_is_passed_through(client, monkeypatch):
    asked = []

    def fetch(method, url, **kwargs):
        asked.append(url)
        return http.Response(200, PNG)

    monkeypatch.setattr(http, "request", fetch)
    response = client.get("/avatar/", {"ref": comment_ref(URL)})
    assert response.content == PNG and response["Content-Type"] == "image/png"
    assert asked == [URL]


@pytest.mark.parametrize("ref", ["", URL, comment_ref(URL)[:-2]])
def test_unsigned_address_is_not_fetched(client, monkeypatch, ref):
    monkeypatch.setattr(http, "request", lambda *args, **kwargs: pytest.fail("fetched"))
    assert client.get("/avatar/", {"ref": ref}).status_code == 404
