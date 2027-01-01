"""The license of the slides: choosing, presetting, changing and showing it."""

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import translation

from apps.talks import licenses, publishing
from apps.talks.models import Talk, Version

from .test_details import EMPTY
from .test_pages import files, html, make_version, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db
PUBLISH = EMPTY | {"title": "Licht", "publish": "1", "rights": "1"}


@pytest.fixture
def draft(client, owner):  # noqa: F811
    client.force_login(owner)
    return make_version(Talk.objects.create(owner=owner), publish=False)


def upload(client, url="/hochladen/"):
    """The draft of a fresh upload; its file is never read here."""
    response = client.post(url, {"file": SimpleUploadedFile("a.pdf", b"%PDF")})
    assert response.status_code == 302
    return Version.objects.get(pk=response.url.strip("/").split("/")[-1])


def selected(page: str) -> list[str]:
    return [
        part.split('"')[0]
        for part in page.split('<option value="')[1:]
        if " selected>" in part.split("</option>")[0]
    ]


def test_every_license_is_complete():
    combinations = [license.elements for license in licenses.ALL if license.url.startswith(licenses.CC)]
    assert len(set(combinations)) == len(combinations) == 7
    longest = Version._meta.get_field("license").max_length
    for license in licenses.ALL:
        assert len(license.key) <= longest and license.title and license.text
        for language in ("de", "en"):
            with translation.override(language):
                assert license.deed.startswith("https://")


def test_chosen_in_the_draft_and_shown_in_the_player(client, draft):
    page = html(client.get(f"/entwurf/{draft.pk}/"))
    assert 'name="license"' in page and "by-4.0" in selected(page)
    assert client.post(f"/entwurf/{draft.pk}/", PUBLISH | {"license": "by-nc-4.0"}).status_code == 302
    draft.refresh_from_db()
    assert (draft.license, draft.state) == ("by-nc-4.0", Version.State.PUBLISHED)
    client.logout()
    page = html(client.get(f"/p/{draft.talk_id}/"))
    assert "CC BY-NC 4.0</a>" in page and 'rel="license ' in page
    facts = page.split('<p class="byline-talk">')[1].split("</p>")[0]
    assert (
        'class="license-mark">Lizenz: <a ' in facts
        and "CC BY-NC 4.0</a>" in facts
        and "<svg" not in facts.split("license-mark")[1]
    )
    assert 'href="https://creativecommons.org/licenses/by-nc/4.0/deed.de"' in page


@pytest.mark.parametrize("sent", [{}, {"license": ""}, {"license": "alles-meins"}])
@pytest.mark.parametrize("stored", ["", "by-4.0"])
def test_no_publication_without_a_license(client, draft, sent, stored):
    Version.objects.filter(pk=draft.pk).update(license=stored)
    page = html(client.post(f"/entwurf/{draft.pk}/", PUBLISH | sent, follow=True))
    draft.refresh_from_db()
    assert (draft.state, draft.license) == (Version.State.READY, stored)
    assert "Bitte wähle eine Lizenz." in page
    assert (stored or licenses.PRESET) in selected(page)


def test_unknown_license_changes_nothing(client, draft, talk):  # noqa: F811
    client.post(f"/entwurf/{draft.pk}/", EMPTY | {"license": "alles-meins"})
    post = EMPTY | {"details": "1", "version": str(talk.current_id), "license": "alles-meins"}
    client.post(f"/p/{talk.pk}/verwalten/", post)
    draft.refresh_from_db()
    talk.current.refresh_from_db()
    assert draft.license == talk.current.license == "by-4.0"


def preset(client, version) -> tuple[str, bool]:
    """What the draft suggests, and whether it says that this is the same as last time."""
    Version.objects.filter(pk=version.pk).update(state=Version.State.READY)
    page = html(client.get(f"/entwurf/{version.pk}/"))
    return selected(page)[-1], "Wie bei deinem letzten Upload." in page


def test_first_upload_and_the_next_ones(client, owner):  # noqa: F811
    client.force_login(owner)
    first = upload(client)
    assert first.license == ""  # only a choice is stored, never the preset
    assert preset(client, first) == ("by-sa-4.0", False)
    client.post(f"/entwurf/{first.pk}/", EMPTY | {"license": "lal-1.3"})
    assert preset(client, upload(client)) == ("lal-1.3", True)
    client.force_login(get_user_model().objects.create(username="sam@other.example"))
    assert preset(client, upload(client)) == ("by-sa-4.0", False)


def test_new_version_keeps_the_license_of_its_talk(client, talk, owner):  # noqa: F811
    client.force_login(owner)
    newer = make_version(Talk.objects.create(owner=owner))
    Version.objects.filter(pk=newer.pk).update(license="cc0-1.0")
    assert preset(client, upload(client, f"/p/{talk.pk}/verwalten/")) == ("by-4.0", False)


def test_changed_later_without_touching_older_versions(client, talk, owner):  # noqa: F811
    client.force_login(owner)
    first, second = talk.current, make_version(talk)
    draft = make_version(talk, publish=False)
    page = html(client.get(f"/p/{talk.pk}/verwalten/"))
    assert "Wer die Folien schon unter CC BY 4.0 bekommen hat" in page
    for license in ("by-sa-4.0", "by-nc-nd-4.0", "cc0-1.0"):
        post = EMPTY | {"details": "1", "version": str(second.pk), "license": license}
        assert client.post(f"/p/{talk.pk}/verwalten/", post).status_code == 302
        second.refresh_from_db()
        assert second.license == license
    first.refresh_from_db()
    draft.refresh_from_db()
    assert (first.license, draft.license) == ("by-4.0", "cc0-1.0")
    assert "CC BY 4.0</a>" in html(client.get(f"/p/{talk.pk}/v/1/s/1/"))
    assert "CC0 1.0</a>" in html(client.get(f"/p/{talk.pk}/"))


def test_old_tab_does_not_bring_back_the_license(client, talk, owner):  # noqa: F811
    client.force_login(owner)
    url, post = f"/p/{talk.pk}/verwalten/", EMPTY | {"details": "1", "version": str(talk.current_id)}
    assert 'name="license_was" value="by-4.0"' in html(client.get(url))
    client.post(url, post | {"license_was": "by-4.0", "license": "by-nc-nd-4.0"})
    client.post(url, post | {"license_was": "by-4.0", "license": "by-4.0", "title": "Nordlicht"})
    talk.current.refresh_from_db()
    assert (talk.current.title, talk.current.license) == ("Nordlicht", "by-nc-nd-4.0")


def test_outdated_form_and_foreign_user_change_nothing(client, talk, owner):  # noqa: F811
    old = talk.current
    current = make_version(talk)
    post = EMPTY | {"details": "1", "version": str(old.pk), "license": "cc0-1.0"}
    client.force_login(owner)
    assert selected(html(client.post(f"/p/{talk.pk}/verwalten/", post), 400)).count("cc0-1.0") == 0
    client.force_login(get_user_model().objects.create(username="sam@other.example"))
    assert client.post(f"/p/{talk.pk}/verwalten/", post | {"version": str(current.pk)}).status_code == 404
    old.refresh_from_db()
    current.refresh_from_db()
    assert old.license == current.license == "by-4.0"


def test_talk_without_a_license_stays_so_until_somebody_chooses(client, talk, owner):  # noqa: F811
    Version.objects.filter(pk=talk.current_id).update(license="")
    page = html(client.get(f"/p/{talk.pk}/"))
    assert "Keine Lizenz angegeben" in page and 'rel="license' not in page
    client.force_login(owner)
    url, post = f"/p/{talk.pk}/verwalten/", EMPTY | {"details": "1", "version": str(talk.current_id)}
    page = html(client.get(url))
    assert '<option value="" selected>' in page and "Wer die Folien schon unter" not in page
    client.post(url, post | {"title": "Nordlicht", "license": ""})
    talk.current.refresh_from_db()
    assert (talk.current.title, talk.current.license) == ("Nordlicht", "")
    client.post(url, post | {"license": "by-nd-4.0"})
    talk.current.refresh_from_db()
    assert talk.current.license == "by-nd-4.0"


def test_image_descriptions_do_not_touch_the_license(client, talk, owner):  # noqa: F811
    publishing.correct(talk, str(talk.current_id), alts={1: "Bild"})
    talk.current.refresh_from_db()
    assert talk.current.license == "by-4.0"
