"""Material offers stay private until accepted and can be taken back; a profile holds several talks."""

import pytest
from django.contrib.auth import get_user_model

from apps.talks import publishing
from apps.talks.models import MaterialOffer, Slide, Talk, Version

pytestmark = pytest.mark.django_db

LINK = "https://video.example/w/abc?start=12m43s"


@pytest.fixture
def owner():
    return get_user_model().objects.create(username="lea@social.example")


def make_talk(owner, title):
    talk = Talk.objects.create(owner=owner)
    version = Version.objects.create(talk=talk, title=title, source_name="a.pdf", state=Version.State.READY)
    Slide.objects.create(version=version, position=1, text=title)
    publishing.publish(version)
    talk.refresh_from_db()
    return talk


def offer(client, talk, scope="slide"):
    return client.post(f"/p/{talk.pk}/v/1/s/1/vorschlagen/", {"link": LINK, "scope": scope})


def as_visitor(client, acct="jo@other.example"):
    session = client.session
    session["identity"] = {"acct": acct, "url": "https://other.example/@jo", "name": "Jo"}
    session.save()


@pytest.mark.parametrize("scope", ["slide", "talk"])
def test_offer_is_private_until_accepted_and_removable(client, owner, scope):
    talk = make_talk(owner, "Erster Vortrag")
    page = f"/p/{talk.pk}/v/1/s/1/"
    as_visitor(client)
    offer(client, talk, scope)
    item = MaterialOffer.objects.get()
    assert (item.slide is None) == (scope == "talk")
    assert LINK not in client.get(page).content.decode()

    client.force_login(owner)
    client.post(f"/vorschlag/{item.pk}/", {"action": "accept"})
    assert LINK in client.get(page).content.decode()

    client.post(f"/vorschlag/{item.pk}/", {"action": "remove"})
    assert not MaterialOffer.objects.exists()
    assert LINK not in client.get(page).content.decode()


def test_strangers_can_neither_accept_nor_remove(client, owner):
    talk = make_talk(owner, "Erster Vortrag")
    as_visitor(client)
    offer(client, talk)
    item = MaterialOffer.objects.get()
    for action in ("accept", "remove"):
        as_visitor(client, "mallory@evil.example")
        assert client.post(f"/vorschlag/{item.pk}/", {"action": action}).status_code == 404
    item.refresh_from_db()
    assert item.state == MaterialOffer.State.PENDING


def test_profile_lists_several_talks(client, owner):
    make_talk(owner, "Erster Vortrag")
    make_talk(owner, "Zweiter Vortrag")
    page = client.get(f"/u/{owner.username}/").content.decode()
    assert "Erster Vortrag" in page and "Zweiter Vortrag" in page
