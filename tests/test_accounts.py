"""Fediverse accounts on the pages: the account in front, the display name within reach."""

import re

import pytest

from apps.talks import interactions
from apps.talks.models import MaterialOffer, Speaker

from .test_facets import fedi, make_due, refresh_all, state  # noqa: F401
from .test_pages import files, html, owner, talk  # noqa: F401
from .test_stats import announced

pytestmark = pytest.mark.django_db

LEA = "lea@social.example"
SAM = "sam@other.example"


def known(acct, **values):
    entry = {"avatar": "", "name": "", "url": "", "at": 0} | values
    interactions._write({"talks": {}, "people": interactions.read()["people"] | {acct: entry}})


def link(page, acct):
    """The attributes of the first link of this account."""
    return dict(re.findall(r'([\w-]+)="([^"]*)"', re.search(rf"<a ([^>]*)>@{acct}</a>", page)[1]))


def add_sam(talk):  # noqa: F811
    Speaker.objects.create(talk=talk, name="Sam Beispiel", acct=SAM, state=Speaker.State.AGREED)


def test_link_offers_name_service_and_talks(client, talk):  # noqa: F811
    add_sam(talk)
    known(LEA, name='Lea "L" <b>', url="https://social.example/users/lea")
    for address in ("/", f"/p/{talk.pk}/"):
        page = html(client.get(address))
        assert link(page, LEA)["data-url"] == "https://social.example/users/lea"
        assert link(page, LEA)["data-known"] == "Lea &quot;L&quot; &lt;b&gt;"
        sam = link(page, SAM)
        assert sam["data-known"] == "Sam Beispiel"  # as agreed for this talk
        assert sam["data-url"] == "https://other.example/@sam"  # not looked up yet
        assert sam["href"] == sam["data-talks"] == f"/u/{SAM}/"


@pytest.mark.parametrize("params", [{}, {"q": "Polarlicht", "ansicht": "folien"}])
def test_names_in_group_headings_filter_and_profile(client, talk, params):  # noqa: F811
    add_sam(talk)
    known(SAM, name="Sam B.")
    page = html(client.get("/", params | {"gruppe": "person"}))
    assert re.search(rf"@{SAM}</a></h2>\s*<span class=\"known\">Sam B.</span>", page)
    assert f">@{SAM} · Sam B.</option>" in page and f">@{LEA}</option>" in page
    page = html(client.get(f"/u/{SAM}/"))
    assert "<strong>Sam B.</strong>" in page and 'href="https://other.example/@sam"' in page


def test_sender_of_material_has_no_talks(client, talk):  # noqa: F811
    MaterialOffer.objects.create(
        talk=talk,
        sender_acct=SAM,
        sender_url="https://other.example/users/sam",
        link="https://example.org/",
        state=MaterialOffer.State.ACCEPTED,
    )
    sam = link(html(client.get(f"/p/{talk.pk}/")), SAM)
    assert sam["href"] == sam["data-url"] == "https://other.example/users/sam" and not sam["data-talks"]


def test_worker_collects_name_and_address(talk, fedi):  # noqa: F811
    lea = fedi.add_server(accounts=["lea"])
    announced(talk, lea)
    interactions._write({"talks": {}, "people": {LEA: {"avatar": "", "at": 9e12}}})  # earlier release
    refresh_all()
    person = interactions.person(LEA)
    assert (person["name"], person["url"]) == ("Lea", f"{lea.base}/@lea")
    lea.close()
    make_due()
    refresh_all()
    assert interactions.person(LEA)["name"] == "Lea"  # a failure keeps it


def test_names_without_an_answer_of_the_service(talk, monkeypatch):  # noqa: F811
    monkeypatch.setattr(interactions, "_profile", lambda *args: None)
    talk.owner.first_name = "Lea from signing in"
    talk.owner.save()
    add_sam(talk)
    refresh_all()
    assert interactions.person(LEA)["name"] == "Lea from signing in"
    assert interactions.person(SAM)["name"] == "Sam Beispiel"
    talk.speakers.update(name="Sam Neu")
    make_due()
    refresh_all()
    assert interactions.person(SAM)["name"] == "Sam Neu"  # a fallback is not kept


def test_sender_of_a_video(client, talk):  # noqa: F811
    MaterialOffer.objects.create(
        talk=talk,
        sender_acct=SAM,
        sender_url="https://other.example/users/sam",
        link="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        state=MaterialOffer.State.ACCEPTED,
    )
    page = html(client.get(f"/p/{talk.pk}/"))
    assert 'class="videos"' in page
    assert link(page, SAM)["data-url"] == "https://other.example/users/sam"


@pytest.mark.parametrize(
    ("given", "shown"), [("Lea :verified: Muster", "Lea Muster"), (None, ""), ("x" * 200, "x" * 100)]
)
def test_display_names_are_tidied(given, shown):
    assert interactions._display_name({"display_name": given}) == shown
