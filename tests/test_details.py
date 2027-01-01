"""Date, event, description and tags of a talk."""

from datetime import UTC, datetime, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone, translation

from apps.talks import dates
from apps.talks.models import Origin, Talk, Version

from .test_pages import files, html, make_version, owner, talk  # noqa: F401

EMPTY = {"day": "", "month": "", "year": "", "event": "", "description": "", "tags": ""}


@pytest.mark.parametrize(
    "entered, stored, german, english",
    [
        (("2007",), "2007", "2007", "2007"),
        (("2007", "10"), "2007-10", "Oktober 2007", "October 2007"),
        (("2009", "3", "5"), "2009-03-05", "5. März 2009", "March 5, 2009"),
        (("2008", "2", "29"), "2008-02-29", "29. Februar 2008", "Feb. 29, 2008"),
    ],
)
def test_date_keeps_its_precision(entered, stored, german, english):
    assert dates.parse(*entered) == stored
    for language, text in (("de", german), ("en", english)):
        with translation.override(language):
            assert dates.label(stored) == text
    again = dates.fields(stored)
    assert dates.parse(again["year"], again["month"], again["day"]) == stored


def test_no_date_is_allowed():
    assert dates.parse("", " ", "") == ""


@pytest.mark.parametrize(
    "entered, message",
    [
        (("2009", "", "3"), "fehlt der Monat"),
        (("", "3", ""), "fehlt das Jahr"),
        (("2009", "2", "31"), "gibt es nicht"),
        (("2009", "2", "29"), "gibt es nicht"),
        (("2009", "0", ""), "gibt es nicht"),
        (("2009", "13", ""), "gibt es nicht"),
        (("1899",), "zwischen 1900"),
        (("9999",), "zwischen 1900"),
        (("20_9",), "als Zahlen"),
        (("-200",), "als Zahlen"),
        (("9" * 5000,), "als Zahlen"),
    ],
)
def test_wrong_dates_are_explained(entered, message):
    with pytest.raises(dates.InvalidDate, match=message):
        dates.parse(*entered)


def test_future_is_limited_to_one_year():
    day = timezone.localdate() + timedelta(days=365)
    assert dates.parse(str(day.year), str(day.month), str(day.day)) == day.isoformat()
    day += timedelta(days=1)
    with pytest.raises(dates.InvalidDate):
        dates.parse(str(day.year), str(day.month), str(day.day))


@pytest.mark.django_db
def test_overview_is_ordered_by_date(client, owner):  # noqa: F811
    def add(title, value="", uploaded=None):
        new = Talk.objects.create(owner=owner, date=value)
        if uploaded:
            Origin.objects.create(
                talk=new,
                service="Slideshare",
                url=f"https://slides.example/{title}",
                published_at=uploaded,
                counted_at=uploaded,
            )
        make_version(new, title=title)

    add("Tag-genau", "2009-03-25")
    add("Nur-Jahr", "2009")
    add("Vorjahr", "2008-11")
    add("Ohne-Datum")
    add("Nur-Monat", "2009-03")
    add("Nur-Upload", uploaded=datetime(2009, 6, 17, 12, tzinfo=UTC))
    expected = ["Ohne-Datum", "Nur-Upload", "Tag-genau", "Nur-Monat", "Nur-Jahr", "Vorjahr"]
    for path in ("/", "/u/lea@social.example/"):
        page = html(client.get(path))
        assert sorted(expected, key=lambda title: page.index(f"<strong>{title}")) == expected
    assert '<time datetime="2009-06-17">hochgeladen am 17. Juni 2009</time>' in page
    assert '<time datetime="2009-03">März 2009</time>' in page
    assert '<time datetime="2009">2009</time>' in page
    today = timezone.localdate().isoformat()
    assert f'<time datetime="{today}">hochgeladen am {dates.label(today)}</time>' in page


@pytest.mark.django_db
def test_owner_edits_details_of_a_published_talk(client, owner, talk):  # noqa: F811
    client.force_login(owner)
    url = f"/p/{talk.pk}/verwalten/"
    response = client.post(
        url,
        EMPTY
        | {
            "details": "1",
            "version": talk.current_id,
            "year": "2007",
            "month": "10",
            "event": " LIBER   Workshop ",
            "description": "Eins\r\n<script>alert(1)</script>",
            "tags": "METS, , Goobi,METS",
        },
    )
    assert response.status_code == 302
    talk.refresh_from_db()
    assert (talk.date, talk.event) == ("2007-10", "LIBER Workshop")
    assert talk.description == "Eins\n<script>alert(1)</script>"
    assert talk.tag_list == ["METS", "Goobi"]
    make_version(talk, texts=("Neu",))
    for number in (1, 2):
        page = html(client.get(f"/p/{talk.pk}/v/{number}/s/1/"))
        assert "Oktober 2007" in page and "LIBER Workshop" in page
        assert ">METS</a>" in page and ">Goobi</a>" in page
        assert "&lt;script&gt;alert(1)" in page and "<script>alert(1)" not in page
    page = html(client.get(url))
    assert '<option value="10" selected>Oktober</option>' in page and 'value="METS, Goobi"' in page


@pytest.mark.django_db
def test_wrong_date_keeps_input_and_stored_value(client, owner, talk):  # noqa: F811
    Talk.objects.filter(pk=talk.pk).update(date="2007")
    client.force_login(owner)
    wrong = EMPTY | {
        "details": "1",
        "version": talk.current_id,
        "year": "2009",
        "month": "2",
        "day": "31",
        "event": "Neuer Ort",
    }
    page = html(client.post(f"/p/{talk.pk}/verwalten/", wrong), 400)
    assert "Dieses Datum gibt es nicht." in page
    assert 'value="31"' in page and 'value="Neuer Ort"' in page
    talk.refresh_from_db()
    assert (talk.date, talk.event) == ("2007", "")


@pytest.mark.django_db
def test_details_belong_to_the_owner(client, talk):  # noqa: F811
    client.force_login(get_user_model().objects.create(username="sam@other.example"))
    post = EMPTY | {"details": "1", "version": talk.current_id, "year": "1999"}
    assert client.post(f"/p/{talk.pk}/verwalten/", post).status_code == 404
    talk.refresh_from_db()
    assert talk.date == ""


@pytest.mark.django_db
def test_first_draft_takes_details(client, owner):  # noqa: F811
    version = make_version(Talk.objects.create(owner=owner), publish=False)
    client.force_login(owner)
    url = f"/entwurf/{version.pk}/"
    assert 'name="year"' in html(client.get(url))

    post = EMPTY | {
        "title": "Neuer Titel",
        "alt-1": "Bild",
        "publish": "1",
        "rights": "1",
        "license": "by-4.0",
    }
    page = html(client.post(url, post | {"day": "3", "year": "2009"}), 400)
    assert "Zum Tag fehlt der Monat." in page
    assert 'value="Neuer Titel"' in page and ">Bild</textarea>" in page  # nothing typed is lost
    version.refresh_from_db()
    assert version.state == Version.State.READY

    assert client.post(url, post | {"year": "2009"}).status_code == 302
    version.refresh_from_db()
    assert version.state == Version.State.PUBLISHED
    assert version.talk.date == "2009"


@pytest.mark.django_db
def test_later_draft_cannot_change_public_details(client, owner, talk):  # noqa: F811
    Talk.objects.filter(pk=talk.pk).update(date="2007")
    draft = make_version(talk, publish=False)
    client.force_login(owner)
    url = f"/entwurf/{draft.pk}/"
    assert 'name="year"' not in html(client.get(url))
    assert client.post(url, EMPTY | {"title": "Neu", "year": "1999"}).status_code == 302
    talk.refresh_from_db()
    assert talk.date == "2007"


@pytest.mark.django_db
def test_talk_without_details_shows_only_its_license(client, talk):  # noqa: F811
    section = html(client.get(f"/p/{talk.pk}/")).split("Über den Vortrag")[1].split("</section>")[0]
    assert "CC BY 4.0</a>" in section and "Schlagwörter:" not in section
