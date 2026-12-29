"""The overview in groups: years by default, or people, events and tags."""

import re

import pytest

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


def test_switch_keeps_search_and_filters(client, talks):  # noqa: F811
    page = html(client.get("/", {"von": "2009", "gruppe": "person"}))
    assert 'href="/?von=2009&amp;filter=1" data-group="jahr"' in page
    assert 'href="/?von=2009&amp;filter=1&amp;gruppe=schlagwort"' in page
    assert 'data-group="person" aria-current="true"' in page
    assert 'name="gruppe" value="person" form="search" data-group-field>' in page
    assert 'href="/?filter=1&amp;gruppe=person" data-filter-reset' in page


def test_search_results_keep_the_choice_without_switch(client, talks):  # noqa: F811
    page = html(client.get("/", {"q": "Polarlicht", "gruppe": "person"}))
    assert "data-group=" not in page and 'class="group"' not in page
    assert 'name="gruppe" value="person"' in page


def test_filters_and_grouping_add_up(client, talks):  # noqa: F811
    assert groups(client, veranstaltung="LIBER", gruppe="person") == [("@lea@social.example", ["Alpha"])]
    assert groups(client, von="2009", gruppe="person") == [
        ("@lea@social.example", ["Beta"]),
        ("@sam@other.example", ["Delta", "Gamma"]),
    ]
