"""Events: shared data, who may change it, and its pages."""

from importlib import import_module

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management import call_command

from apps.talks import events, publishing, search, wikidata
from apps.talks.models import Event, Talk

from .test_pages import files, html, make_version, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db


def user(name):
    return get_user_model().objects.create(username=name)


def details(talk, event, hashtag=None):  # noqa: F811
    publishing.save_details(talk, "", event, "", "", hashtag)
    talk.refresh_from_db()
    return talk.occasion


def form(**values):
    return dict.fromkeys(("name", "start", "end", "place", "website", "hashtag", "wikidata_id"), "") | values


def test_spellings_share_one_event(talk):  # noqa: F811
    first = details(talk, "Chaos  Camp")
    other = Talk.objects.create(owner=user("sam@social.example"))
    assert details(other, "chaos camp") == first
    assert other.event == "Chaos Camp" and Event.objects.count() == 1
    assert details(other, "") is None and other.event == ""


def test_only_speakers_of_the_event_and_admins_edit(client, talk, owner):  # noqa: F811
    event = details(talk, "Chaos Camp")
    url = f"/veranstaltung/{event.pk}/bearbeiten/"
    assert client.get(url).status_code == 302  # sign in first
    client.force_login(owner)
    assert client.get(url).status_code == 200

    stranger = user("sam@social.example")
    client.force_login(stranger)
    assert client.get(url).status_code == 403
    assert client.post(url, form(name="Meins")).status_code == 403

    # A draft is not enough.
    draft = Talk.objects.create(owner=stranger)
    details(draft, "Chaos Camp")
    make_version(draft, publish=False)
    assert client.get(url).status_code == 403

    call_command("set_admin", "sam@social.example")
    assert client.get(url).status_code == 200


def test_withdrawn_talk_gives_no_right(client, talk, owner):  # noqa: F811
    event = details(talk, "Chaos Camp")
    publishing.withdraw(talk)
    client.force_login(owner)
    assert client.get(f"/veranstaltung/{event.pk}/bearbeiten/").status_code == 403


def test_edit_reaches_talks_search_and_overview(client, talk, owner):  # noqa: F811
    event = details(talk, "Chaos Camp")
    client.force_login(owner)
    values = form(
        name="Sommerlager 2025", start="25.3.2025", end="2025-03-27", hashtag="#Lager25", place="Zehdenick"
    )
    assert client.post(f"/veranstaltung/{event.pk}/bearbeiten/", values).status_code == 302
    event.refresh_from_db()
    talk.refresh_from_db()
    assert (talk.event, event.start, event.hashtag) == ("Sommerlager 2025", "2025-03-25", "Lager25")
    assert event.updated_by == owner
    assert search.search("Sommerlager")
    page = html(client.get(f"/veranstaltung/{event.pk}/"))
    assert "#Lager25" in page and "Zehdenick" in page and talk.current.title in page
    assert "#Lager25" in html(client.get(f"/p/{talk.pk}/"))
    overview = html(client.get("/?gruppe=veranstaltung"))
    assert f'href="/veranstaltung/{event.pk}/"' in overview and "#Lager25" in overview


@pytest.mark.parametrize(
    "bad",
    [
        {"name": ""},
        {"start": "2025-03-25", "end": "2025-03-01"},
        {"start": "bald"},
        {"website": "http://example.org"},
        {"website": "javascript:alert(1)"},
        {"hashtag": "re:publica"},
        {"hashtag": "2025"},
    ],
)
def test_wrong_values_are_refused(client, talk, owner, bad):  # noqa: F811
    event = details(talk, "Chaos Camp")
    client.force_login(owner)
    response = client.post(f"/veranstaltung/{event.pk}/bearbeiten/", form(**({"name": "Chaos Camp"} | bad)))
    assert response.status_code == 400
    event.refresh_from_db()
    assert (event.name, event.hashtag, event.website) == ("Chaos Camp", "", "")


def test_only_admins_join_two_events(talk, owner):  # noqa: F811
    event = details(talk, "Camp")
    other_talk = Talk.objects.create(owner=user("sam@social.example"))
    other = details(other_talk, "Chaos Camp")
    make_version(other_talk)
    other.hashtag = "Camp25"
    other.save()
    with pytest.raises(events.NameTaken):
        events.update(event, form(name="chaos camp"), owner)
    events.update(event, form(name="Chaos Camp"), owner, admin=True)
    other_talk.refresh_from_db()
    assert other_talk.occasion == event and other_talk.event == "Chaos Camp"
    assert event.hashtag == "Camp25" and Event.objects.count() == 1


def test_a_deleted_talk_gives_no_right(client, talk, owner):  # noqa: F811
    event = details(talk, "Chaos Camp")
    publishing.delete_talk(talk)
    client.force_login(owner)
    assert client.get(f"/veranstaltung/{event.pk}/bearbeiten/").status_code == 403
    assert client.get(f"/veranstaltung/{event.pk}/").status_code == 404


def test_event_of_drafts_only_stays_private(client, owner):  # noqa: F811
    event = details(Talk.objects.create(owner=owner), "Geheimtreffen")
    assert client.get(f"/veranstaltung/{event.pk}/").status_code == 404


def test_wikidata_only_on_request(client, talk, owner, monkeypatch):  # noqa: F811
    event = details(talk, "Chaos Camp")
    client.force_login(owner)
    asked = []
    found = wikidata.Candidate("Q1", "Camp 2025", "Lager", "2025-08", "", "Mildenberg", "", "camp25")
    monkeypatch.setattr(wikidata, "search", lambda query, language: asked.append(query) or [found])
    monkeypatch.setattr(wikidata, "get", lambda qid, language: found)
    url = f"/veranstaltung/{event.pk}/bearbeiten/"
    client.get(url)
    assert asked == []
    assert "?wikidata=Q1" in html(client.get(url, {"suche": "Camp"}))
    page = html(client.get(url, {"wikidata": "Q1"}))
    assert 'value="camp25"' in page and 'value="Mildenberg"' in page and 'value="Chaos Camp"' in page
    event.refresh_from_db()
    assert event.place == ""  # nothing is stored before "Speichern"


def test_migration_unifies_existing_names(owner):  # noqa: F811
    names = ["Chaos Camp", "Chaos Camp", "chaos  camp", ""]
    made = [Talk.objects.create(owner=owner, event=name) for name in names]
    import_module("apps.talks.migrations.0005_events").create_events(apps, None)
    for item in made:
        item.refresh_from_db()
    assert [t.event for t in made] == ["Chaos Camp", "Chaos Camp", "Chaos Camp", ""]
    assert Event.objects.get().name == "Chaos Camp" and made[3].occasion is None


def test_a_name_nobody_uses_can_be_taken(talk, owner):  # noqa: F811
    event = details(talk, "Chaos Camp")
    draft = Talk.objects.create(owner=user("sam@social.example"))
    other = details(draft, "Camp 2025")
    other.place = "Geheim"
    other.save()
    events.update(event, form(name="Camp 2025"), owner)
    draft.refresh_from_db()
    assert draft.occasion == event and event.place == "" and Event.objects.count() == 1


def test_an_old_form_keeps_the_renamed_event(client, talk, owner):  # noqa: F811
    event = details(talk, "Chaos Camp")
    events.update(event, form(name="Sommerlager"), owner)
    client.force_login(owner)
    values = dict.fromkeys(("day", "month", "year", "tags", "hashtag"), "")
    values |= {
        "details": "1",
        "version": talk.current_id,
        "event": "Chaos Camp",
        "event_was": "Chaos Camp",
        "description": "Neu",
    }
    assert client.post(f"/p/{talk.pk}/verwalten/", values).status_code == 302
    talk.refresh_from_db()
    assert talk.occasion == event and talk.event == "Sommerlager" and talk.description == "Neu"


def test_hashtags_open_the_wall(client, talk, settings):  # noqa: F811
    event = details(talk, "Chaos Camp", "LichtHackspace")
    Event.objects.filter(pk=event.pk).update(hashtag="Camp25")
    wall = 'href="https://rstockm.github.io/mastowall/?server=https://mastodon.social&amp;hashtags='
    for url in (f"/veranstaltung/{event.pk}/", "/?gruppe=veranstaltung", f"/p/{talk.pk}/"):
        assert f'{wall}Camp25"' in html(client.get(url)), url
    assert f'{wall}LichtHackspace"' in html(client.get(f"/p/{talk.pk}/"))
    settings.HASHTAG_WALL_URL, settings.HASHTAG_SERVERS = "", ["https://social.example"]
    assert 'href="https://social.example/tags/Camp25"' in html(client.get(f"/veranstaltung/{event.pk}/"))
