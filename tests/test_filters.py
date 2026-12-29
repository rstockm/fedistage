"""Filters of the overview and search by the details of a talk."""

import pytest
from django.contrib.auth import get_user_model

from apps.talks import publishing, search
from apps.talks.models import MaterialOffer, Talk

from .test_pages import announce, files, html, make_version, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db


@pytest.fixture
def talks(owner):  # noqa: F811
    sam = get_user_model().objects.create(username="sam@other.example")

    def add(title, person, date, event="", tags="", language="de"):
        new = Talk.objects.create(owner=person, date=date, event=event, tags=tags)
        version = make_version(new, title=title, publish=False)
        version.language = language
        version.save()
        publishing.publish(version)
        new.refresh_from_db()
        return new

    return {
        "Alpha": add("Alpha", owner, "2007", "LIBER", "METS, Goobi"),
        "Beta": add("Beta", owner, "2009-03", "Bibliothekartag", "Goobi Tagung"),
        "Gamma": add("Gamma", sam, "2009-03-25", tags="goobi", language="en"),
        "Delta": add("Delta", sam, "2012-05"),
    }


def shown(client, **params):
    page = html(client.get("/", params, headers={"X-Fragment": "1"}))
    assert "<html" not in page
    return {name for name in ("Alpha", "Beta", "Gamma", "Delta") if f"<strong>{name}</strong>" in page}


@pytest.mark.parametrize(
    "params, expected",
    [
        ({}, {"Alpha", "Beta", "Gamma", "Delta"}),
        ({"von": "2009"}, {"Beta", "Gamma", "Delta"}),
        ({"bis": "2009"}, {"Alpha", "Beta", "Gamma"}),
        ({"von": "2009", "bis": "2009"}, {"Beta", "Gamma"}),
        ({"von": "2009", "bis": "2007"}, {"Alpha", "Beta", "Gamma"}),  # either order
        ({"person": "sam@other.example"}, {"Gamma", "Delta"}),
        ({"veranstaltung": "LIBER"}, {"Alpha"}),
        ({"schlagwort": "GOOBI"}, {"Alpha", "Gamma"}),  # whole tag, any case
        ({"sprache": "en"}, {"Gamma"}),
        ({"person": "sam@other.example", "bis": "2009"}, {"Gamma"}),
        ({"person": "sam@other.example", "veranstaltung": "LIBER"}, set()),
        ({"von": "abc", "person": "' OR 1=1", "gespraech": "x"}, {"Alpha", "Beta", "Gamma", "Delta"}),
    ],
)
def test_filters_narrow_the_overview(client, talks, params, expected):
    assert shown(client, **params) == expected


def test_conversation_and_material(client, talks):
    page = html(client.get("/"))
    assert 'name="gespraech"' not in page and 'name="material"' not in page
    announce(talks["Alpha"])
    for link in ("https://video.example/1", "https://video.example/2"):
        MaterialOffer.objects.create(
            talk=talks["Beta"], sender_acct="a@b.example", sender_url="https://b.example/@a",
            link=link, state=MaterialOffer.State.ACCEPTED,
        )  # fmt: skip
    MaterialOffer.objects.create(
        talk=talks["Gamma"], sender_acct="a@b.example", sender_url="https://b.example/@a",
        link="https://video.example/3",
    )  # fmt: skip
    assert shown(client, gespraech="1") == {"Alpha"}
    assert shown(client, material="1") == {"Beta"}
    assert "2 Folien" in html(client.get("/", {"material": "1"}))  # not multiplied by the links


def test_search_and_filter_apply_together(client, talks):
    def hits(**params):
        page = html(client.get("/", {"q": "Polarlicht"} | params))
        return {name for name, new in talks.items() if f"/p/{new.pk}/v/1/s/2/" in page}

    assert hits() == set(talks)
    assert hits(bis="2009", person="lea@social.example") == {"Alpha", "Beta"}
    assert hits(veranstaltung="LIBER", sprache="en") == set()


def test_filter_comes_before_the_limit_of_hits(talks):
    wanted = talks["Delta"]
    assert len(search.search("Polarlicht", limit=1)) == 1
    found = search.search("Polarlicht", limit=1, talks=[wanted.pk])
    assert found == [wanted.current.slides.get(position=2).pk]
    assert search.search("Polarlicht", talks=[]) == []


def test_choices_come_from_published_talks_only(client, owner, talks):  # noqa: F811
    draft = Talk.objects.create(owner=owner, date="1999", tags="Geheim")
    make_version(draft, publish=False)
    publishing.save_details(talks["Delta"], "2001", "Zurückgezogenes", "", "Vorbei")
    publishing.withdraw(talks["Delta"])
    page = html(client.get("/"))
    assert '<option value="2009">' in page and '<option value="METS">' in page
    for hidden in ("1999", "Geheim", "2001", "Zurückgezogenes", "Vorbei"):
        assert hidden not in page


def test_useless_filters_are_left_out(client, talk):  # noqa: F811
    page = html(client.get("/"))
    assert "data-filters" in page
    for name in ("von", "person", "veranstaltung", "schlagwort", "sprache"):
        assert f'name="{name}"' not in page


def test_page_describes_its_state(client, talks):
    page = html(client.get("/"))
    assert 'class="filters"' in page and 'aria-expanded="false"' in page
    assert 'class="filters open"' in html(client.get("/", {"filter": "1"}))
    response = client.get("/", {"schlagwort": "METS", "von": "2007"})
    page = html(response)
    assert 'class="filters open"' in page and '<option value="METS" selected>' in page
    assert "data-filter-count>2</span>" in page
    assert "X-Fragment" in response["Vary"]
    page = html(client.get("/", {"person": "sam@other.example", "veranstaltung": "LIBER"}))
    assert "Kein Vortrag passt zu diesen Filtern." in page
    other = html(client.get(f"/p/{talks['Alpha'].pk}/"))
    assert 'href="/?filter=1"' in other and "data-filters" not in other
    assert 'href="/?schlagwort=METS"' in other


def test_details_are_searchable(client, talk):  # noqa: F811
    first = talk.current.slides.get(position=1).pk
    publishing.save_details(talk, "", "Bibliothekskongress", "Über Eisbären", "METS, Goobi")
    for word in ("kongress", "eisbär", "goobi"):
        assert search.search(word) == [first]
    assert "1 Folie gefunden" in html(client.get("/", {"q": "Bibliothekskongress", "ansicht": "folien"}))
    publishing.save_details(talk, "", "Bibliothekskongress", "", "METS")
    assert search.search("goobi") == [] and search.search("mets") == [first]
    make_version(talk, texts=("Neu",))
    assert len(search.search("mets")) == 1
    publishing.withdraw(talk)
    publishing.save_details(talk, "", "Bibliothekskongress", "", "METS")
    assert search.search("mets") == []


def test_details_of_a_draft_are_not_found(owner):  # noqa: F811
    draft = Talk.objects.create(owner=owner)
    make_version(draft, publish=False)
    publishing.save_details(draft, "", "Geheimtreffen", "", "")
    assert search.search("Geheimtreffen") == []
