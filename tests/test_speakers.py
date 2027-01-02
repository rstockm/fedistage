"""Co-speakers: naming, consent through the personal link, and what the public sees."""

# ruff: noqa: F811 - fixtures imported from other tests

import re

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from apps.talks import interactions, publishing, search
from apps.talks.models import Speaker, Talk, Version
from config.accesslog import masked

from .test_details import EMPTY
from .test_pages import files, html, make_version, owner, talk  # noqa: F401
from .test_session import fedi, fedi_settings  # noqa: F401

pytestmark = pytest.mark.django_db
SAM = "sam@other.example"
State = Speaker.State


@pytest.fixture
def draft(owner):
    return make_version(Talk.objects.create(owner=owner), publish=False)


def add(talk, name="Kim", state=State.OPEN, acct=""):
    return Speaker.objects.create(talk=talk, name=name, state=state, acct=acct)


def visitor(acct=""):
    client = Client()
    if acct:
        session = client.session
        session["identity"] = {"acct": acct, "url": "", "base": "https://other.example", "name": "Sam"}
        session.save()
    return client


def url(person):
    return f"/mitvortragend/{person.pk}/"


def reply(client, person, answer, **data):
    response = client.post(url(person), {"answer": answer} | data)
    person.refresh_from_db()
    return response


# The owner


def test_owner_adds_confirms_and_removes_in_the_draft(client, owner, draft):
    client.force_login(owner)
    page = f"/entwurf/{draft.pk}/"
    client.post(page, {"title": "Neuer Titel", "speaker_name": "  Kim   Muster "})
    person = Speaker.objects.get()
    draft.refresh_from_db()
    assert (person.name, person.state, draft.title) == ("Kim Muster", State.OPEN, "Neuer Titel")
    assert url(person) in html(client.get(page))
    client.post(page, {"speaker_vouch": person.pk})
    person.refresh_from_db()
    assert person.state == State.VOUCHED
    client.post(page, {"speaker_remove": person.pk})
    assert not Speaker.objects.exists()
    assert client.get(url(person)).status_code == 404
    assert client.post(page, {"speaker_remove": "x"}).status_code == 302


def test_a_wrong_date_keeps_the_typed_name(client, owner, draft):
    client.force_login(owner)
    response = client.post(f"/entwurf/{draft.pk}/", {"year": "x", "speaker_name": "Kim"})
    assert 'name="speaker_name" value="Kim"' in html(response, 400)
    assert not Speaker.objects.exists()


def test_others_cannot_change_the_list(owner, talk):
    person = add(talk, state=State.AGREED, acct=SAM)
    sam = Client()
    sam.force_login(get_user_model().objects.create(username=SAM))
    manage = f"/p/{talk.pk}/verwalten/"
    assert sam.post(manage, {"speakers": 1, "speaker_remove": person.pk}).status_code == 404
    # The ID of a person in somebody else's talk does nothing in one's own.
    other = Talk.objects.create(owner=get_user_model().objects.get(username=SAM))
    sam.post(f"/p/{other.pk}/verwalten/", {"speakers": 1, "speaker_remove": person.pk})
    assert Speaker.objects.filter(pk=person.pk).exists()


def test_at_most_ten(client, owner, talk):
    for number in range(publishing.MAX_SPEAKERS):
        add(talk, str(number))
    client.force_login(owner)
    response = client.post(f"/p/{talk.pk}/verwalten/", {"speakers": 1, "speaker_name": "Kim"}, follow=True)
    assert "passen nicht" in html(response)
    assert talk.speakers.count() == publishing.MAX_SPEAKERS


@pytest.mark.parametrize(
    ("state", "public"),
    [(State.OPEN, False), (State.DECLINED, False), (State.AGREED, True), (State.VOUCHED, True)],
)
def test_publishing_waits_for_everybody(client, owner, draft, state, public):
    add(draft.talk, state=state)
    client.force_login(owner)
    response = client.post(
        f"/entwurf/{draft.pk}/", {"rights": 1, "publish": 1, "license": "by-4.0"}, follow=True
    )
    draft.refresh_from_db()
    assert (draft.state == Version.State.PUBLISHED) == public
    assert ("Es fehlt die Zustimmung von: Kim" in html(response)) != public


def test_a_name_typed_while_publishing_counts(client, owner, draft):
    client.force_login(owner)
    client.post(
        f"/entwurf/{draft.pk}/", {"rights": 1, "publish": 1, "license": "by-4.0", "speaker_name": "Kim"}
    )
    draft.refresh_from_db()
    assert draft.state == Version.State.READY


def test_an_eleventh_name_stops_publishing(client, owner, draft):
    for number in range(publishing.MAX_SPEAKERS):
        add(draft.talk, str(number), State.VOUCHED)
    client.force_login(owner)
    client.post(
        f"/entwurf/{draft.pk}/", {"rights": 1, "publish": 1, "license": "by-4.0", "speaker_name": "Kim"}
    )
    draft.refresh_from_db()
    assert draft.state == Version.State.READY


def test_owner_cannot_override_a_refusal(talk):
    person = add(talk, state=State.DECLINED)
    assert not publishing.vouch(talk, person.pk)
    person.refresh_from_db()
    assert person.state == State.DECLINED


def test_announcement_mentions_accounts_and_names_the_others(client, owner, talk):
    add(talk, "Sam", State.AGREED, SAM)
    add(talk, "Kim", State.VOUCHED)
    add(talk, "Offen")
    client.force_login(owner)
    assert f"Mit @{SAM}, Kim\n" in html(client.get(f"/p/{talk.pk}/verwalten/"))


def test_long_announcement_keeps_whole_mentions_and_the_link(client, owner, talk):
    accounts = [f"{'x' * 60}{number}@other.example" for number in range(9)]
    for acct in accounts:
        add(talk, "Sam", State.AGREED, acct)
    client.force_login(owner)
    text = html(client.get(f"/p/{talk.pk}/verwalten/")).split('maxlength="450">')[1].split("</textarea>")[0]
    names = next(line for line in text.splitlines() if line.startswith("Mit ")).removeprefix("Mit ")
    assert len(text) <= 450 and f"/p/{talk.pk}/" in text
    assert set(names.split(", ")) < {f"@{acct}" for acct in accounts}


def test_administration_finds_named_persons(client, owner, talk):
    add(talk, "Kim Muster")
    owner.is_staff = True
    owner.save()
    client.force_login(owner)
    title = talk.current.title
    assert title in html(client.get("/verwaltung/?q=muster"))
    assert title not in html(client.get("/verwaltung/?q=niemand"))


def test_the_access_log_hides_personal_links(talk):
    path = url(add(talk))
    assert masked(f"{path}bild/1.png") == "/mitvortragend/-/bild/1.png"
    assert masked("/p/1/") == "/p/1/"


# The personal link


def test_kim_agrees_without_an_account(draft):
    person, client = add(draft.talk), visitor()
    response = client.get(url(person))
    page = html(response)
    assert draft.title in page and f"{url(person)}bild/2.png" in page
    assert "og:" not in page and draft.title not in page.split("</title>")[0]
    assert "no-store" in response["Cache-Control"] and "noindex" in response["X-Robots-Tag"]
    picture = client.get(f"{url(person)}bild/1.png")
    assert picture.status_code == 200 and "no-store" in picture["Cache-Control"]
    person.refresh_from_db()
    assert person.state == State.OPEN  # looking is not agreeing
    reply(client, person, "name")
    assert (person.state, person.acct) == (State.AGREED, "")


def test_the_page_says_what_a_refusal_means(draft):
    person, client = add(draft.talk), visitor()
    blocked, online = (
        "Der Vortrag bleibt unveröffentlicht, bis @lea@social.example",
        "Der Vortrag bleibt online",
    )
    page = html(client.get(url(person)))
    assert blocked in page and online not in page
    assert "Jetzt fehlt noch deine Antwort" in html(visitor(SAM).get(url(person)))
    reply(client, person, "decline")
    assert blocked in html(client.get(url(person)))
    reply(client, person, "name")
    assert "Zustimmung zurückziehen" in html(client.get(url(person)))
    publishing.publish(draft)
    page = html(client.get(url(person)))
    assert online in page and blocked not in page and "Meinen Namen entfernen" in page


def test_the_preview_shows_text_and_image_descriptions(draft):
    draft.slides.filter(position=1).update(text="", alt_text="Ein grüner Bogen")
    draft.slides.filter(position=2).update(alt_text="")
    person, client = add(draft.talk), visitor()
    page = html(client.get(url(person)))
    assert "Polarlicht am Dach" in page and "<p>Ein grüner Bogen</p>" in page
    reply(client, person, "decline")
    assert "Polarlicht am Dach" not in html(client.get(url(person)))


def test_no_preview_after_a_refusal(draft):
    person, client = add(draft.talk), visitor()
    reply(client, person, "decline")
    assert person.state == State.DECLINED
    assert draft.title not in html(client.get(url(person)))
    assert client.get(f"{url(person)}bild/1.png").status_code == 404


def test_the_license_is_shown_before_agreeing(draft):
    person, client = add(draft.talk), visitor()
    Version.objects.filter(pk=draft.pk).update(license="")
    assert "Noch keine Lizenz" in html(client.get(url(person)))
    Version.objects.filter(pk=draft.pk).update(license="by-sa-4.0")
    page = html(client.get(url(person)))
    assert "CC BY-SA 4.0</a>" in page and "@lea@social.example kann sie später ändern" in page
    assert page.index("CC BY-SA 4.0</a>") < page.index('name="answer"')
    reply(client, person, "decline")
    assert "CC BY-SA" not in html(client.get(url(person)))


def test_a_new_license_keeps_the_answer(client, owner, talk):
    person = add(talk, state=State.AGREED)
    correction = make_version(talk, publish=False)
    Version.objects.filter(pk=correction.pk).update(license="by-nd-4.0")
    assert "CC BY 4.0</a>" in html(visitor().get(url(person)))
    client.force_login(owner)
    data = EMPTY | {"details": "1", "version": str(talk.current_id), "title": "Licht"}
    data |= {"license": "cc0-1.0", "license_was": "by-4.0"}
    assert client.post(f"/p/{talk.pk}/verwalten/", data).status_code == 302
    person.refresh_from_db()
    assert person.state == State.AGREED
    assert "CC0 1.0</a>" in html(visitor().get(url(person)))


def test_drafts_of_corrections_stay_private(talk):
    person, client = add(talk), visitor()
    make_version(talk, title="Geheime Korrektur", publish=False)
    assert "Geheime Korrektur" not in html(client.get(url(person)))
    assert client.get(f"{url(person)}bild/1.png").status_code == 404


def test_withdrawn_and_unknown(talk):
    person, client = add(talk), visitor()
    publishing.withdraw(talk)
    assert client.get(url(person)).status_code == 410
    assert reply(client, person, "name").status_code == 410
    assert person.state == State.OPEN
    assert client.get("/mitvortragend/00000000-0000-4000-8000-000000000000/").status_code == 404


def test_sam_signs_in_and_links(draft, fedi):
    home = fedi.add_server(accounts=["sam"])
    person, client = add(draft.talk, "Sam"), visitor()
    assert reply(client, person, "link").status_code == 302
    assert person.state == State.OPEN
    login = {"account": home.handle("sam"), "need": "consent", "next": url(person)}
    response = client.post("/login/", login)
    response = client.get("/oauth/callback", home.approve(response.url))
    assert response.url == url(person)
    person.refresh_from_db()
    assert person.state == State.OPEN  # signing in alone is not agreeing
    assert not get_user_model().objects.filter(username=home.handle("sam")).exists()
    reply(client, person, "link", acct=home.handle("sam"))
    assert (person.state, person.acct) == (State.AGREED, home.handle("sam"))


def test_only_the_shown_account_is_linked(draft):
    person = add(draft.talk)
    reply(visitor(SAM), person, "link", acct="jo@other.example")
    assert (person.state, person.acct) == (State.OPEN, "")


def test_a_linked_answer_belongs_to_the_account(draft):
    person = add(draft.talk, state=State.AGREED, acct=SAM)
    for client in (visitor(), visitor("mallory@evil.example")):
        for answer in ("name", "decline", "link"):
            reply(client, person, answer, acct="mallory@evil.example")
            assert (person.state, person.acct) == (State.AGREED, SAM)
    reply(visitor(SAM), person, "decline")
    assert person.state == State.DECLINED


@pytest.mark.parametrize("acct", [SAM, "Sam@other.example", "lea@social.example"])
def test_an_account_is_named_once(draft, acct):
    add(draft.talk, "Sam", State.AGREED, SAM)
    person = add(draft.talk, "Kim")
    reply(visitor(acct), person, "link", acct=acct)
    assert (person.state, person.acct) == (State.OPEN, "")


# The public


def test_only_agreed_names_are_public(client, talk):
    add(talk, "Sam Beispiel", State.AGREED, SAM)
    add(talk, "Kim Muster", State.VOUCHED)
    add(talk, "Offene Person")
    add(talk, "Abgelehnte Person", State.DECLINED)
    for address in ("/", f"/p/{talk.pk}/", f"/u/{SAM}/"):
        page = html(client.get(address))
        assert re.search(rf'href="/u/{SAM}/"[^>]* data-known="Sam Beispiel"[^>]*>@{SAM}</a>', page)
        assert page.index("lea@social.example") < page.index("Sam Beispiel") < page.index("Kim Muster")
        assert "Offene Person" not in page and "Abgelehnte Person" not in page


def test_filter_groups_and_pictures_know_linked_accounts(client, talk, monkeypatch, settings, tmp_path):
    add(talk, "Sam", State.AGREED, SAM)
    add(talk, "Jo", State.DECLINED, "jo@other.example")
    page = html(client.get(f"/?gruppe=person&person={SAM}"))
    assert f'<option value="{SAM}" selected>' in page and "jo@other.example" not in page
    assert re.search(rf'<h2><a [^>]*href="/u/{SAM}/"[^>]*>@{SAM}</a></h2>', page)
    assert "2 Folien" in page  # not multiplied by the co-speakers
    assert client.get("/u/jo@other.example/").status_code == 404

    settings.STATE_DIR = tmp_path
    monkeypatch.setattr(interactions, "_quiet_until", 0.0)
    asked = []
    monkeypatch.setattr(interactions, "_profile", lambda acct, base: asked.append(acct))
    interactions.refresh_one()
    monkeypatch.setattr(interactions, "_quiet_until", 0.0)
    interactions.refresh_one()
    assert set(asked) == {SAM, "lea@social.example"}


def test_sam_removes_the_own_name(client, owner, talk):
    person = add(talk, "Sam Beispiel")
    sam = visitor(SAM)
    reply(sam, person, "link", acct=SAM)
    assert search.search("Beispiel") and talk.current.title in html(client.get(f"/u/{SAM}/"))
    reply(sam, person, "decline")
    assert not search.search("Beispiel")
    assert client.get(f"/u/{SAM}/").status_code == 404
    assert "Sam Beispiel" not in html(client.get(f"/p/{talk.pk}/"))
    client.force_login(owner)
    assert "Sam Beispiel ist nicht einverstanden" in html(client.get("/meine/"))
    with pytest.raises(publishing.ConsentMissing):
        make_version(talk)


def test_names_are_searchable_from_the_first_publication(draft):
    add(draft.talk, "Kim Muster", State.VOUCHED)
    publishing.publish(draft)
    assert search.search("Muster")
    publishing.remove_speaker(draft.talk, Speaker.objects.get().pk)
    assert not search.search("Muster")
