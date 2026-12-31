"""The overview in groups: years by default, or people, events and tags."""

import re

import pytest

from apps.talks import views_public

from .test_filters import talks  # noqa: F401
from .test_pages import files, html, owner  # noqa: F401

pytestmark = pytest.mark.django_db


def groups(client, **params):
    """Headings with the talks below them, in the order of the page."""
    page = html(client.get("/", params, headers={"X-Fragment": "1"}))
    found = []
    for heading, title in re.findall(r"<h2>(?:<a [^>]*>)?([^<]+)|<strong>([^<]+)</strong>", page):
        if heading:
            found.append((heading, []))
        else:
            found[-1][1].append(title)
    return found


@pytest.mark.parametrize(
    "by, expected",
    [
        ("", [("2012", ["Delta"]), ("2009", ["Gamma", "Beta"]), ("2007", ["Alpha"])]),
        ("unknown", [("2012", ["Delta"]), ("2009", ["Gamma", "Beta"]), ("2007", ["Alpha"])]),
        ("person", [("@lea@social.example", ["Beta", "Alpha"]), ("@sam@other.example", ["Delta", "Gamma"])]),
        (
            "veranstaltung",
            [("Bibliothekartag", ["Beta"]), ("LIBER", ["Alpha"]), ("Ohne Veranstaltung", ["Delta", "Gamma"])],
        ),
        (
            "schlagwort",
            [
                ("goobi", ["Gamma", "Alpha"]),
                ("Goobi Tagung", ["Beta"]),
                ("METS", ["Alpha"]),
                ("Ohne Schlagwort", ["Delta"]),
            ],
        ),
    ],
)
def test_overview_is_grouped(client, talks, by, expected):  # noqa: F811
    assert groups(client, gruppe=by) == expected


@pytest.mark.parametrize(
    "by, expected",
    [
        ("", "4 Vorträge"),
        ("jahr", "3 Jahre"),
        ("person", "2 Personen"),
        ("veranstaltung", "2 Veranstaltungen"),
        ("schlagwort", "3 Schlagworte"),
    ],
)
def test_headline_counts_the_chosen_unit(client, talks, by, expected):  # noqa: F811
    page = html(client.get("/", {"gruppe": by} if by else {}))
    assert expected in re.sub("<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", page).group(1))


def test_years_are_named_once_a_grouping_was_chosen(client, talks):  # noqa: F811
    start = html(client.get("/"))
    assert 'href="/" data-name="gruppe" data-value="jahr"' in start
    assert 'href="/?gruppe=jahr" data-name="gruppe" data-value="jahr"' in html(client.get("/?gruppe=person"))


def test_switch_keeps_search_and_filters(client, talks):  # noqa: F811
    page = html(client.get("/", {"von": "2009", "gruppe": "person"}))
    assert 'href="/?von=2009&amp;filter=1&amp;gruppe=jahr" data-name="gruppe" data-value="jahr"' in page
    assert 'href="/?von=2009&amp;filter=1&amp;gruppe=schlagwort"' in page
    assert 'data-value="person" aria-current="true"' in page
    assert 'name="gruppe" value="person" form="search" data-field="gruppe">' in page
    assert 'href="/?filter=1&amp;gruppe=person" data-filter-reset' in page
    assert 'data-name="ansicht"' not in page  # only a search has two views


def test_search_shows_grouped_talks(client, talks):  # noqa: F811
    params = {"q": "Polarlicht", "gruppe": "person"}
    assert groups(client, **params) == [
        ("@lea@social.example", ["Beta", "Alpha"]),
        ("@sam@other.example", ["Delta", "Gamma"]),
    ]
    page = html(client.get("/", params))
    assert "4 Vorträge gefunden" in page and "1 Folie passt" in page
    assert f'href="/p/{talks["Alpha"].pk}/v/1/s/2/"' in page  # the cover opens the hit
    assert 'href="/?q=Polarlicht&amp;gruppe=person&amp;ansicht=folien"' in page
    assert 'class="clear" href="/?gruppe=person"' in page  # lifting the search keeps the grouping


def test_search_shows_grouped_slides(client, talks):  # noqa: F811
    page = html(client.get("/", {"q": "Polarlicht", "ansicht": "folien"}))
    assert re.findall(r"<h2>(\d{4})</h2>", page) == ["2012", "2009", "2007"]
    assert page.count('class="card hit"') == 4 and "4 Folien gefunden" in page
    assert 'name="ansicht" value="folien" form="search" data-field="ansicht">' in page


def test_slide_view_shows_the_best_hits_only(client, talks, monkeypatch):  # noqa: F811
    monkeypatch.setattr(views_public, "SLIDE_HITS", 3)
    page = html(client.get("/", {"q": "Polarlicht", "ansicht": "folien"}))
    assert page.count('class="card hit"') == 3 and "Die 3 besten von 4 Folien" in page


def test_search_without_hits_offers_no_switch(client, talks):  # noqa: F811
    page = html(client.get("/", {"q": "Nirgendwo"}))
    assert "Nichts gefunden" in page and 'class="segments"' not in page


def test_filters_and_grouping_add_up(client, talks):  # noqa: F811
    assert groups(client, veranstaltung="LIBER", gruppe="person") == [("@lea@social.example", ["Alpha"])]
    assert groups(client, von="2009", gruppe="person") == [
        ("@lea@social.example", ["Beta"]),
        ("@sam@other.example", ["Delta", "Gamma"]),
    ]
