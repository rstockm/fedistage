"""The selection window of the overview and the numbers the worker collects for it."""

import re

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils.http import urlencode
from django.utils.timezone import now

from apps.talks import interactions
from apps.talks.avatar import comment_ref
from apps.talks.models import Origin, SlidePost

from .fakemasto import FakeFediverse
from .test_filters import talks  # noqa: F401
from .test_pages import files, html, owner, talk  # noqa: F401
from .test_stats import announced

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def state(settings, tmp_path, monkeypatch):
    settings.STATE_DIR = tmp_path
    monkeypatch.setattr(interactions, "_quiet_until", 0.0)
    monkeypatch.setattr(interactions, "SPACING_SECONDS", 0)


@pytest.fixture
def fedi(settings):
    settings.FEDI_ALLOW_LOOPBACK = True
    cache.clear()
    with FakeFediverse() as fediverse:
        yield fediverse


def capsules(client, **params):
    """(anchor, group, markup) of every capsule, in the order of the window."""
    page = html(client.get("/", params, headers={"X-Fragment": "1"}))
    return re.findall(r'<a class="capsule" href="#(g-\d+)" title="([^"]*)">(.*?)</a>', page, re.S)


def names(client, **params):
    return [name for _anchor, name, _markup in capsules(client, **params)]


def total(markup):
    return int(re.search(r'<span aria-hidden="true">(\d+)</span>', markup)[1])


def collected(numbers):
    interactions._write(
        {"talks": {str(t.pk): {"n": n, "status": "1", "at": 0} for t, n in numbers.items()}, "people": {}}
    )


def origin(talk, **numbers):  # noqa: F811
    Origin.objects.create(
        talk=talk,
        service="slideshare",
        url=f"https://old.example/{talk.pk}",
        published_at=now(),
        counted_at=now(),
        **numbers,
    )


def refresh_all():
    interactions._quiet_until = 0.0
    done = 0
    while interactions.refresh_one():
        done += 1
        assert done < 10
    return done


def make_due():
    data = interactions.read()
    for entry in [*data["talks"].values(), *data["people"].values()]:
        entry["at"] = 0
    interactions._write(data)


def test_sum_of_announcement_slide_pictures_and_origin(client, talk, fedi):  # noqa: F811
    lea, sam, jo = (fedi.add_server(accounts=[name]) for name in ("lea", "sam", "jo"))
    uri = announced(talk, lea)
    sam.like("sam", uri)
    jo.boost("jo", uri)
    sam.post("sam", "Question?", reply_to=uri)
    picture = lea.post("lea", "Slide 2", reply_to=uri)  # not a comment
    SlidePost.objects.create(slide=talk.current.slides.last(), kind=SlidePost.Kind.IMAGE, uri=picture)
    sam.like("sam", picture)
    jo.boost("jo", picture)
    jo.post("jo", "Nice one", reply_to=picture)
    origin(talk, views=1000, likes=3, downloads=4)
    refresh_all()
    assert interactions.read()["talks"][str(talk.pk)]["n"] == 6
    assert total(capsules(client)[0][2]) == 13


def test_one_entry_per_call_and_failures_keep_the_last_value(talk, fedi):  # noqa: F811
    lea = fedi.add_server(accounts=["lea"])
    sam = fedi.add_server(accounts=["sam"])
    lea.avatar = f"{lea.base}/avatars/lea.png"
    sam.like("sam", announced(talk, lea))
    assert interactions.refresh_one()
    data = interactions.read()
    assert len(data["talks"]) + len(data["people"]) == 1
    assert interactions.refresh_one()
    assert not interactions.refresh_one()
    data = interactions.read()
    assert data["talks"][str(talk.pk)]["n"] == 1
    assert data["people"]["lea@social.example"]["avatar"] == lea.avatar

    lea.close()
    make_due()
    assert refresh_all() == 2
    later = interactions.read()
    assert later["talks"][str(talk.pk)]["n"] == 1
    assert later["people"]["lea@social.example"]["avatar"] == lea.avatar
    assert later["talks"][str(talk.pk)]["at"] > 0  # waits for the next round


def test_person_has_initials_and_collected_picture(client, talk, fedi):  # noqa: F811
    lea = fedi.add_server(accounts=["lea"])
    announced(talk, lea)
    refresh_all()  # only the placeholder so far
    ((_anchor, name, markup),) = capsules(client, gruppe="person")
    assert name == "@lea@social.example · Lea" and ">@lea <small>Lea</small></span>" in markup
    assert 'class="face" aria-hidden="true">L</span>' in markup

    lea.avatar = f"{lea.base}/avatars/lea.png"
    make_due()
    refresh_all()
    markup = capsules(client, gruppe="person")[0][2]
    address = f"{reverse('comment-avatar')}?{urlencode({'ref': comment_ref(lea.avatar)})}"
    assert f'aria-hidden="true">L<img src="{address}"' in markup
    assert 'class="face"' not in capsules(client)[0][2]  # only people


def test_page_asks_no_other_server(client, talk, fedi):  # noqa: F811
    lea = fedi.add_server(accounts=["lea"])
    announced(talk, lea)
    lea.requests.clear()
    for by in ("jahr", "person"):
        assert capsules(client, gruppe=by)
    assert lea.requests == []


def test_order(client, talks):  # noqa: F811
    collected({talks["Alpha"]: 9, talks["Delta"]: 1, talks["Gamma"]: 2})
    assert names(client) == ["2012", "2009", "2007"]  # years: newest first
    assert names(client, gruppe="person") == ["@lea@social.example", "@sam@other.example"]
    # By interactions, then number of talks; the group without event stays last although it leads.
    assert names(client, gruppe="veranstaltung") == ["LIBER", "Bibliothekartag", "Ohne Veranstaltung"]
    assert names(client, gruppe="schlagwort") == ["goobi", "METS", "Goobi Tagung", "Ohne Schlagwort"]


def test_cover_is_the_latest_talk_with_a_pile(client, talks, owner):  # noqa: F811
    def cover(markup, talk):  # noqa: F811
        return reverse("slide-thumb", args=[talk.pk, talk.current.number, 1]) in markup

    found = {name: markup for _anchor, name, markup in capsules(client)}
    assert cover(found["2012"], talks["Delta"]) and 'class="cover"' in found["2012"]
    assert cover(found["2009"], talks["Gamma"]) and 'class="cover two"' in found["2009"]
    talks["Alpha"].date = talks["Delta"].date = "2009-01"
    talks["Alpha"].save()
    talks["Delta"].save()
    ((_anchor, _name, markup),) = capsules(client)
    assert cover(markup, talks["Gamma"]) and 'class="cover many"' in markup


def test_search_and_filters_limit_the_capsules(client, talks):  # noqa: F811
    assert names(client, veranstaltung="LIBER", gruppe="person") == ["@lea@social.example"]
    assert names(client, von="2009") == ["2012", "2009"]
    assert names(client, q="Alpha") == ["2007"]
    ((_anchor, _name, markup),) = capsules(client, q="Polarlicht", ansicht="folien", veranstaltung="LIBER")
    assert "1 Vortrag<" in markup
    assert names(client, q="Nirgendwo") == []


@pytest.mark.parametrize("params", [{}, {"q": "Polarlicht", "ansicht": "folien"}])
@pytest.mark.parametrize("by", ["jahr", "person", "veranstaltung", "schlagwort"])
def test_capsules_point_at_their_strips(client, talks, params, by):  # noqa: F811
    collected({talks["Alpha"]: 9})  # so that the window has another order than the page
    page = html(client.get("/", params | {"gruppe": by}))
    strips = dict(re.findall(r'<li class="group" id="(g-\d+)">\s*<h2>(?:<a [^>]*>)?([^<]+)', page))
    found = capsules(client, gruppe=by, **params)
    assert strips == {anchor: name for anchor, name, _markup in found}


def test_deleted_talks_are_forgotten_even_if_nothing_is_due(talk):  # noqa: F811
    collected({talk: 3})
    talk.delete()
    assert not interactions.refresh_one()
    assert interactions.read() == {"talks": {}, "people": {}}


def test_odd_failure_does_not_hold_up_the_others(talk, monkeypatch):  # noqa: F811
    talk.status_base, talk.status_id = "https://social.example", "1"
    talk.save()

    def broken(*args):
        raise RuntimeError("odd answer")

    monkeypatch.setattr(interactions, "_count", broken)
    monkeypatch.setattr(interactions, "_profile", broken)
    assert refresh_all() == 2
    assert interactions.read()["talks"][str(talk.pk)]["n"] == 0


def test_entries_are_spaced(talk, monkeypatch):  # noqa: F811
    monkeypatch.setattr(interactions, "SPACING_SECONDS", 5)
    monkeypatch.setattr(interactions, "_profile", lambda *args: None)
    assert interactions.refresh_one()
    assert interactions._quiet_until > 0
    assert not interactions.refresh_one()
