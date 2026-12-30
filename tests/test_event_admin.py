"""The events in the administration area."""

import pytest

from apps.talks import search
from apps.talks.models import Event, Talk

from .test_events import details, user
from .test_pages import files, html, make_version, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db

LIST = "/verwaltung/veranstaltungen/"


@pytest.fixture
def admin(client):
    person = user("root@social.example")
    person.is_staff = True
    person.save()
    client.force_login(person)
    return person


def test_only_admins(client, talk, owner):  # noqa: F811
    event = details(talk, "Camp")
    client.force_login(owner)
    for url in (LIST, f"{LIST}{event.pk}/"):
        assert client.get(url).status_code == 404
        assert client.post(url, {"delete": "1", "confirm": "1"}).status_code in (404, 405)
    assert Event.objects.count() == 1


def test_lists_all_events_also_unused_ones(client, talk, admin):  # noqa: F811
    details(talk, "Chaos Camp")
    Event.objects.create(name="Tippfehler", key="tippfehler")
    page = html(client.get(LIST))
    assert "Chaos Camp" in page and "Tippfehler" in page and "nicht öffentlich" in page
    page = html(client.get(LIST, {"q": "tipp"}))
    assert "Tippfehler" in page and "Chaos Camp" not in page


def test_merge_moves_talks_and_fills_gaps(client, talk, admin):  # noqa: F811
    target = details(talk, "Chaos Camp")
    draft = Talk.objects.create(owner=user("sam@social.example"))
    make_version(draft)
    source = details(draft, "Camp")
    Event.objects.filter(pk=source.pk).update(hashtag="Camp25", place="Zehdenick")
    Event.objects.filter(pk=target.pk).update(place="Mildenberg")
    url = f"{LIST}{source.pk}/"
    client.post(url, {"merge": "1", "target": target.pk})  # not confirmed
    assert Event.objects.count() == 2
    client.post(url, {"merge": "1", "target": target.pk, "confirm": "1"})
    draft.refresh_from_db()
    target.refresh_from_db()
    assert draft.occasion == target and draft.event == "Chaos Camp" and Event.objects.count() == 1
    assert (target.hashtag, target.place) == ("Camp25", "Mildenberg")
    assert len(search.search("Chaos")) >= 2


def test_delete_keeps_the_talks(client, talk, admin):  # noqa: F811
    event = details(talk, "Chaos Camp")
    client.post(f"{LIST}{event.pk}/", {"delete": "1", "confirm": "1"})
    talk.refresh_from_db()
    assert talk.occasion is None and talk.event == "" and not Event.objects.exists()
    assert not search.search("Chaos")
    assert client.get(f"/p/{talk.pk}/").status_code == 200


def test_merge_keeps_dates_as_a_pair_and_reports_a_vanished_target(client, talk, admin):  # noqa: F811
    target = details(talk, "Chaos Camp")
    Event.objects.filter(pk=target.pk).update(start="2025-08", hashtag="Camp25")
    source = Event.objects.create(name="Camp", key="camp", start="2023-08-15", end="2023-08-19")
    assert "Chaos Camp" in html(client.get(LIST, {"q": "#camp25"}))
    url = f"{LIST}{source.pk}/"
    response = client.post(url, {"merge": "1", "target": "999999", "confirm": "1"}, follow=True)
    assert "gibt es nicht mehr" in html(response) and Event.objects.count() == 2
    client.post(url, {"merge": "1", "target": target.pk, "confirm": "1"})
    target.refresh_from_db()
    assert (target.start, target.end) == ("2025-08", "")
