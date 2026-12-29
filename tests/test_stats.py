"""Likes, boosts and comments on the cards of the overview."""

import pytest
from django.core.cache import cache

from apps.talks import conversations

from .fakemasto import FakeFediverse
from .test_pages import files, html, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db


@pytest.fixture
def fedi(settings):
    settings.FEDI_ALLOW_LOOPBACK = True
    cache.clear()
    with FakeFediverse() as fediverse:
        yield fediverse


def announced(talk, server):  # noqa: F811
    uri = server.post("lea", "Talk")
    talk.status_base, talk.status_id = server.base, server.local_id(uri)
    talk.status_uri = talk.status_url = uri
    talk.save()
    return uri


def test_only_numbers_above_zero(client, talk, fedi):  # noqa: F811
    lea = fedi.add_server(accounts=["lea"])
    sam = fedi.add_server(accounts=["sam"])
    uri = announced(talk, lea)
    sam.like("sam", uri)
    sam.post("sam", "Question?", reply_to=uri)
    page = html(client.get(f"/p/{talk.pk}/zahlen/"))
    assert "1 Like<" in page and "1 Kommentar<" in page and "Boost" not in page
    assert f'data-stats="/p/{talk.pk}/zahlen/"' in html(client.get("/"))


def test_nothing_without_announcement_or_server(client, talk):  # noqa: F811
    cache.clear()
    assert html(client.get(f"/p/{talk.pk}/zahlen/")).strip() == ""
    assert "data-stats" not in html(client.get("/"))
    talk.status_base, talk.status_id = "http://127.0.0.1:9", "1"
    talk.save()
    assert html(client.get(f"/p/{talk.pk}/zahlen/")).strip() == ""


def test_busy_server_asks_to_come_back(client, talk):  # noqa: F811
    cache.clear()
    talk.status_base, talk.status_id = "https://social.example", "1"
    talk.save()
    taken = [conversations._fetching.acquire(blocking=False) for _ in range(2)]
    try:
        assert all(taken)
        assert client.get(f"/p/{talk.pk}/zahlen/").status_code == 503
    finally:
        for _ in range(sum(taken)):
            conversations._fetching.release()
