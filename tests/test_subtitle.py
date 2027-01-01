"""The optional subtitle of a talk: entering, showing and finding it."""

import pytest
from django.contrib.auth import get_user_model

from apps.talks import publishing, search
from apps.talks.models import Talk
from apps.talks.views_studio import ANNOUNCEMENT, _announcement

from .test_details import EMPTY
from .test_pages import announce, files, html, make_version, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db

SUBTITLE = "Ein Jahr <Basteln>"
SHOWN = "Ein Jahr &lt;Basteln&gt;"


def set_subtitle(talk, text=SUBTITLE):  # noqa: F811
    publishing.save_details(talk, "", "", "", "", subtitle=text)


def test_entered_in_the_draft(client, owner):  # noqa: F811
    version = make_version(Talk.objects.create(owner=owner), publish=False)
    client.force_login(owner)
    url = f"/entwurf/{version.pk}/"
    assert 'name="subtitle"' in html(client.get(url))
    post = EMPTY | {
        "title": "Licht",
        "subtitle": SUBTITLE,
        "publish": "1",
        "rights": "1",
        "license": "by-4.0",
    }
    assert client.post(url, post).status_code == 302
    page = html(client.get(f"/p/{version.talk_id}/"))
    assert f'<p class="subtitle" lang="de">{SHOWN}</p>' in page and SUBTITLE not in page


def test_changed_and_emptied_after_publication(client, talk, owner):  # noqa: F811
    client.force_login(owner)
    url = f"/p/{talk.pk}/verwalten/"
    post = EMPTY | {"details": "1", "version": str(talk.current_id)}
    for entered, stored in ((f"  {SUBTITLE}\n", SUBTITLE), ("x" * 300, "x" * 200), ("", "")):
        assert client.post(url, post | {"subtitle": entered}).status_code == 302
        talk.refresh_from_db()
        assert talk.subtitle == stored and talk.versions.count() == 1
    page = html(client.post(url, post | {"subtitle": "Getippt", "day": "3"}), 400)
    assert 'value="Getippt"' in page  # nothing typed is lost


def test_someone_else_is_refused(client, talk):  # noqa: F811
    client.force_login(get_user_model().objects.create(username="sam@other.example"))
    post = EMPTY | {"details": "1", "version": str(talk.current_id), "subtitle": "Fremd"}
    assert client.post(f"/p/{talk.pk}/verwalten/", post).status_code == 404
    talk.refresh_from_db()
    assert talk.subtitle == ""


def test_shown_wherever_the_title_is_content(client, talk, owner):  # noqa: F811
    client.force_login(owner)
    paths = (
        "/",
        "/?q=Polarlicht&ansicht=folien",
        "/meine/",
        "/u/lea@social.example/",
        f"/p/{talk.pk}/",
        f"/p/{talk.pk}/v/1/folien/",
        f"/p/{talk.pk}/v/1/s/2/gespraech/",
    )
    announce(talk)
    for path in paths:
        assert 'class="subtitle"' not in html(client.get(path)), path
    set_subtitle(talk)
    for path in paths:
        assert SHOWN in html(client.get(path)), path


def test_link_preview_and_other_versions(client, talk):  # noqa: F811
    set_subtitle(talk)
    make_version(talk, title="Zweite")
    for number in (1, 2):
        page = html(client.get(f"/p/{talk.pk}/v/{number}/s/2/"))
        assert f'<meta property="og:description" content="{SHOWN} · Polarlicht am Dach">' in page
        assert SHOWN not in page.split("<title>")[1].split("</title>")[0]


def test_announcement_names_it_if_it_fits(talk):  # noqa: F811
    set_subtitle(talk)
    lines = _announcement(talk).split("\n")
    assert lines[:2] == ["Licht über dem Hackspace", SUBTITLE] and lines[2].endswith(f"/p/{talk.pk}/")
    set_subtitle(talk, "y" * 200)
    talk.current.title, talk.hashtag = "x" * 200, "z" * 100
    text = _announcement(talk)
    assert "y" not in text and f"/p/{talk.pk}/" in text[:ANNOUNCEMENT]


def test_search_follows_the_subtitle(talk):  # noqa: F811
    set_subtitle(talk)
    first = talk.current.slides.get(position=1).pk
    assert search.search("Basteln") == [first]
    set_subtitle(talk, "Lampen")
    assert search.search("Lampen") == [first] and not search.search("Basteln")


def test_saving_other_details_keeps_it(talk):  # noqa: F811
    set_subtitle(talk)
    publishing.save_details(talk, "2009", "", "", "")
    talk.refresh_from_db()
    assert (talk.subtitle, talk.date) == (SUBTITLE, "2009")


@pytest.mark.parametrize("new, expected", [("Lampen", "Titel\nLampen\nEnde"), ("", "Titel\nEnde")])
def test_prepared_announcement_follows_the_subtitle(client, talk, owner, new, expected):  # noqa: F811
    set_subtitle(talk, "Basteln")
    client.force_login(owner)
    session = client.session
    session["drafts"] = {f"announce:{talk.pk}": "Titel\r\nBasteln\r\nEnde"}
    session.save()
    post = EMPTY | {"details": "1", "version": str(talk.current_id), "subtitle": new}
    client.post(f"/p/{talk.pk}/verwalten/", post)
    assert f">{expected}</textarea>" in html(client.get(f"/p/{talk.pk}/verwalten/"))
