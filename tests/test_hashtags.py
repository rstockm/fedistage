"""Hashtags of talks: suggestions, announcement, posts under them and hiding."""

import pytest
from django.core.cache import cache

from apps.talks import hashtags, publishing
from apps.talks.models import Hidden, Talk

from .fakemasto import FakeFediverse
from .test_events import user
from .test_pages import files, html, owner, talk  # noqa: F401
from .test_stats import announced

pytestmark = pytest.mark.django_db


@pytest.fixture
def fedi(settings):
    settings.FEDI_ALLOW_LOOPBACK = True
    cache.clear()
    with FakeFediverse() as fediverse:
        yield fediverse


@pytest.mark.parametrize(
    "title, event, expected",
    [
        ("Licht über dem Hackspace", "", ["LichtHackspace", "Hackspace"]),
        ("Die Bibliothek als Wolkenfabrik - Cloud-Dienste", "", ["BibliothekWolkenfabrik", "Wolkenfabrik"]),
        ("Datenschutz", "40C3", ["Datenschutz40C3", "Datenschutz"]),
        ("2025", "", []),
        ("", "", []),
    ],
)
def test_suggestions(title, event, expected):
    assert hashtags.suggest(title, event) == expected


def test_clean():
    assert hashtags.clean(" #Grün_1 ") == "Grün_1"
    assert hashtags.clean("") == ""
    for bad in ("2025", "re:publica", "zwei worte", "#", "##a"):
        if bad == "#":
            assert hashtags.clean(bad) == ""
            continue
        with pytest.raises(hashtags.InvalidHashtag):
            hashtags.clean(bad)


def tagged(talk, tag="LichtHackspace", event="Chaos Camp"):  # noqa: F811
    publishing.save_details(talk, "2025-12", event, "", "", tag)  # before the fake posts
    talk.refresh_from_db()
    talk.occasion.hashtag = "Camp25"
    talk.occasion.save()
    return talk


def test_announcement_carries_both_hashtags(client, talk, owner):  # noqa: F811
    tagged(talk)
    client.force_login(owner)
    page = html(client.get(f"/p/{talk.pk}/verwalten/"))
    assert "#LichtHackspace #Camp25</textarea>" in page


def test_invalid_hashtag_is_refused(client, talk, owner):  # noqa: F811
    client.force_login(owner)
    values = dict.fromkeys(("day", "month", "year", "event", "description", "tags"), "")
    response = client.post(
        f"/p/{talk.pk}/verwalten/", values | {"details": "1", "version": talk.current_id, "hashtag": "a b"}
    )
    assert response.status_code == 400
    talk.refresh_from_db()
    assert talk.hashtag == ""


def collected(client, talk):  # noqa: F811
    cache.clear()
    return html(client.get(f"/p/{talk.pk}/v/1/s/1/gespraech/", headers={"X-Fragment": "1"}))


def test_posts_under_the_hashtag(client, talk, owner, fedi, settings):  # noqa: F811
    lea = fedi.add_server(accounts=["lea"])
    sam = fedi.add_server(accounts=["sam", "kim"])
    uri = announced(talk, lea)
    tagged(talk)
    lea.post("lea", "Reply #LichtHackspace", reply_to=uri)
    seen = sam.post("sam", "Seen it #LichtHackspace")
    sam.post("kim", "Also here #LichtHackspace")
    sam.post("sam", "Quiet #LichtHackspace", visibility="unlisted")

    page = collected(client, talk)
    assert "Auch unter #LichtHackspace" in page
    below = page.split("Auch unter #LichtHackspace")[1]
    assert "Seen it" in below and "Also here" in below
    assert "Reply" not in below and "Quiet" not in page
    assert "ausblenden" not in page  # visitors cannot hide

    hide = f"/p/{talk.pk}/ausblenden/"
    assert client.post(hide, {"kind": "post", "uri": seen}).status_code == 403
    client.force_login(user("mallory@social.example"))
    assert client.post(hide, {"kind": "post", "uri": seen}).status_code == 403

    boss = user("boss@social.example")
    boss.is_staff = True
    boss.save()
    client.force_login(boss)
    assert "Beitrag ausblenden" in collected(client, talk)
    client.force_login(owner)
    assert "Beitrag ausblenden" in collected(client, talk)
    client.post(hide, {"kind": "post", "uri": seen})
    page = collected(client, talk)
    assert "Seen it" not in page and "Also here" in page

    acct = f"kim@{sam.base.split('//')[1]}"
    client.post(hide, {"kind": "account", "acct": acct})
    assert "Also here" not in collected(client, talk)
    page = collected(client, talk)
    assert "Ausgeblendet (2)" in page and "Wieder zeigen" in page
    client.post(hide, {"kind": "account", "acct": acct.casefold(), "show": "1"})
    assert "Also here" in collected(client, talk)
    assert Hidden.objects.count() == 1


def test_without_announcement_only_configured_servers(client, talk, fedi, settings):  # noqa: F811
    sam = fedi.add_server(accounts=["sam"])
    tagged(talk)
    sam.post("sam", "Early #LichtHackspace")
    assert "data-src" not in html(client.get(f"/p/{talk.pk}/"))
    settings.HASHTAG_SERVERS = [sam.base]
    assert "data-src" in html(client.get(f"/p/{talk.pk}/"))
    assert "Early" in collected(client, talk)


def test_unreachable_servers_say_so(client, talk, settings, fedi):  # noqa: F811
    tagged(talk)
    settings.HASHTAG_SERVERS = ["http://127.0.0.1:9"]
    assert "gerade nicht erreichbar" in collected(client, talk)


def test_older_posts_are_left_out(client, talk, fedi, settings):  # noqa: F811
    sam = fedi.add_server(accounts=["sam"])
    sam.post("sam", "Long ago #LichtHackspace")
    publishing.save_details(talk, "2026-06", "", "", "", "LichtHackspace")
    settings.HASHTAG_SERVERS = [sam.base]
    assert "Long ago" not in collected(client, talk)


def test_deleting_a_talk_removes_its_hashtag_data(talk):  # noqa: F811
    tagged(talk)
    Hidden.objects.create(talk=talk, kind=Hidden.Kind.ACCOUNT, value="kim@social.example")
    publishing.delete_talk(talk)
    assert not Hidden.objects.exists() and not Talk.objects.exists()
