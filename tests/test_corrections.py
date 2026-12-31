"""Title, language and image descriptions can be corrected after publication."""

import pytest
from django.contrib.auth import get_user_model

from apps.talks import publishing, search
from apps.talks.models import Version

from .test_details import EMPTY
from .test_pages import announce, files, html, make_version, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db


@pytest.fixture
def save(client, owner, talk):  # noqa: F811
    client.force_login(owner)

    def post(**values):
        values = {"version": str(talk.current_id)} | values
        return client.post(f"/p/{talk.pk}/verwalten/", values)

    return post


def details(**values):
    return EMPTY | {"details": "1", "language": "de"} | values


def test_title_and_language_without_a_new_version(client, talk, save):  # noqa: F811
    assert save(**details(title=" Nordlicht ", language="en", year="2009")).status_code == 302
    talk.refresh_from_db()
    assert (talk.current.title, talk.current.language, talk.date) == ("Nordlicht", "en", "2009")
    assert (talk.versions.count(), talk.current.number) == (1, 1)
    assert '<h1 lang="en">Nordlicht</h1>' in html(client.get(f"/p/{talk.pk}/v/1/s/2/"))
    assert search.search("Nordlicht") and not search.search("Hackspace")
    assert 'value="Nordlicht"' in html(client.get(f"/p/{talk.pk}/verwalten/"))


def test_empty_title_and_unknown_language_stay(talk, save):  # noqa: F811
    assert save(**details(title="  ", language="xx")).status_code == 302
    talk.current.refresh_from_db()
    assert (talk.current.title, talk.current.language) == ("Licht über dem Hackspace", "de")


def test_wrong_date_saves_nothing_and_keeps_the_input(talk, save):  # noqa: F811
    page = html(save(**details(title="Nordlicht", day="3", year="2009")), 400)
    assert 'value="Nordlicht"' in page
    talk.current.refresh_from_db()
    assert talk.current.title == "Licht über dem Hackspace"


def test_older_version_keeps_its_title(talk, save):  # noqa: F811
    first = talk.current
    second = make_version(talk)
    save(**details(title="Nordlicht", version=str(second.pk)))
    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.title, second.title) == ("Licht über dem Hackspace", "Nordlicht")


def test_form_of_a_replaced_version_saves_nothing(talk, save):  # noqa: F811
    second = make_version(talk, title="Zweite Fassung")
    page = html(save(**details(title="Nordlicht", description="Lang getippt")), 400)
    # Saving this page again must not put the old title on the new version.
    assert f'name="version" value="{second.pk}"' in page and 'value="Zweite Fassung"' in page
    assert "Inzwischen gilt eine andere Fassung." in page and "Lang getippt</textarea>" in page
    assert save(**{"alts": "1", "alt-1": "Falsche Folie"}).status_code == 302
    talk.refresh_from_db()
    second.refresh_from_db()
    assert (second.title, talk.description) == ("Zweite Fassung", "")
    assert second.slides.get(position=1).alt_text == ""


def test_wrong_date_does_not_hide_a_replaced_version(talk, save):  # noqa: F811
    make_version(talk, title="Zweite Fassung")
    page = html(save(**details(title="Nordlicht", day="3", year="2009")), 400)
    assert f'name="version" value="{talk.current_id}"' in page  # the next save is refused as well


def test_prepared_announcement_follows_the_title(client, talk, save):  # noqa: F811
    session = client.session
    session["drafts"] = {f"announce:{talk.pk}": "Mein Text zu Licht über dem Hackspace!"}
    session.save()
    save(**details(title="Nordlicht"))
    assert "Mein Text zu Nordlicht!" in html(client.get(f"/p/{talk.pk}/verwalten/"))


def test_draft_takes_over_only_what_it_copied(talk, save):  # noqa: F811
    same = make_version(talk, publish=False)
    own = make_version(talk, title="Eigener Titel", publish=False)
    save(**details(title="Nordlicht", language="en"))
    same.refresh_from_db()
    own.refresh_from_db()
    assert (same.title, same.language) == ("Nordlicht", "en")
    assert own.title == "Eigener Titel"


def test_image_descriptions(client, talk, save):  # noqa: F811
    talk.current.slides.filter(position=1).update(alt_text="Bleibt")
    assert save(**{"alts": "1", "alt-2": " Grünes Leuchten ", "alt-9": "Keine Folie"}).status_code == 302
    slides = talk.current.slides.order_by("position")
    assert [slide.alt_text for slide in slides] == ["Bleibt", "Grünes Leuchten"]
    assert slides[1].text == "Polarlicht am Dach"
    talk.current.refresh_from_db()
    assert talk.current.title == "Licht über dem Hackspace"
    assert search.search("Leuchten") == [slides[1].pk]
    assert "Grünes Leuchten" in html(client.get(f"/p/{talk.pk}/v/1/s/2/"))
    save(**{"alts": "1", "alt-2": ""})
    assert slides.get(position=2).alt_text == "" and not search.search("Leuchten")


def test_others_and_withdrawn_talks_are_refused(client, talk, save):  # noqa: F811
    client.force_login(get_user_model().objects.create(username="sam@other.example"))
    assert save(**details(title="Fremd")).status_code == 404
    assert save(**{"alts": "1", "alt-1": "Fremd"}).status_code == 404
    client.force_login(talk.owner)
    publishing.withdraw(talk)
    assert save(**details(title="Zu spät")).status_code == 410
    with pytest.raises(publishing.Outdated):
        publishing.correct(talk, str(talk.current_id), title="Zu spät")
    assert Version.objects.get(pk=talk.current_id).title == "Licht über dem Hackspace"
    assert not search.search("Hackspace")


def test_note_about_the_post_only_when_announced(client, talk, save):  # noqa: F811
    note = "behält den bisherigen Titel"
    assert note not in html(client.get(f"/p/{talk.pk}/verwalten/"))
    announce(talk)
    assert note in html(client.get(f"/p/{talk.pk}/verwalten/"))
