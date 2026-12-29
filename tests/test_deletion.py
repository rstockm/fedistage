"""Permanent deletion of talks and the administrator role."""

from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.db import connection

from apps.talks import publishing, storage, vectors
from apps.talks.models import DeletedOrigin, MaterialOffer, Slide, SlidePost, Talk, Version

from .test_archive import archive, entry, processed, run  # noqa: F401
from .test_pages import files, html, owner, talk  # noqa: F401


def account(name, **fields):
    return get_user_model().objects.create(username=name, **fields)


def index_rows():
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM slide_fts")
        return cursor.fetchone()[0]


def delete(client, talk, **data):  # noqa: F811
    return client.post(f"/p/{talk.pk}/loeschen/", {"confirm": "1"} | data)


@pytest.mark.django_db
def test_author_deletes_everything(client, owner, talk):  # noqa: F811
    version = talk.current
    slide = version.slides.first()
    SlidePost.objects.create(slide=slide, kind="image", uri="https://social.example/p/1")
    MaterialOffer.objects.create(
        talk=talk,
        slide=slide,
        sender_acct="jo@b.example",
        sender_url="https://b.example/@jo",
        link="https://v.example",
    )
    vectors.request(version)
    directory = storage.version_dir(version).parent
    assert directory.exists() and index_rows()
    client.force_login(owner)

    assert delete(client, talk).status_code == 302
    for model in (Talk, Version, Slide, SlidePost, MaterialOffer):
        assert not model.objects.exists()
    assert not index_rows() and not directory.exists() and not vectors.requested(version)
    assert client.get(f"/p/{talk.pk}/").status_code == 404


@pytest.mark.django_db
def test_administrator_deletes_other_talks(client, talk):  # noqa: F811
    client.force_login(account("boss@social.example", is_staff=True))
    assert "lea@social.example" in html(client.get(f"/p/{talk.pk}/loeschen/"))
    response = delete(client, talk)
    assert response.headers["Location"] == "/verwaltung/"
    assert not Talk.objects.exists()


@pytest.mark.django_db
def test_nobody_else_can_delete(client, talk):  # noqa: F811
    for user in (None, account("sam@social.example")):
        if user:
            client.force_login(user)
        assert client.get(f"/p/{talk.pk}/loeschen/").status_code == 404
        assert delete(client, talk).status_code == 404
        assert client.get("/verwaltung/").status_code == 404
    assert Talk.objects.exists()


@pytest.mark.django_db
def test_nothing_happens_without_confirmation(client, owner, talk):  # noqa: F811
    client.force_login(owner)
    talk.status_url = "https://social.example/@lea/1"
    talk.save()
    assert talk.status_url in html(client.get(f"/p/{talk.pk}/loeschen/"))
    client.post(f"/p/{talk.pk}/loeschen/")
    assert Talk.objects.exists()


@pytest.mark.django_db
def test_withdrawn_talk_stays_reachable_for_its_author(client, owner, talk):  # noqa: F811
    publishing.withdraw(talk)
    client.force_login(owner)
    assert f"/p/{talk.pk}/loeschen/" in html(client.get("/meine/"))
    delete(client, talk)
    assert not Talk.objects.exists()


@pytest.mark.django_db
def test_remaining_files_are_reported(client, owner, talk):  # noqa: F811
    client.force_login(owner)
    with patch("apps.talks.publishing.shutil.rmtree", side_effect=PermissionError):
        response = delete(client, talk)
    assert not Talk.objects.exists()
    assert "nicht alle Dateien" in html(client.get(response.headers["Location"]))


@pytest.mark.django_db
def test_administration_lists_and_finds_talks(client, talk):  # noqa: F811
    client.force_login(account("boss@social.example", is_staff=True))
    assert talk.current.title in html(client.get("/verwaltung/"))
    assert talk.current.title in html(client.get("/verwaltung/?q=LEA"))
    assert "Kein Vortrag gefunden" in html(client.get("/verwaltung/?q=nirgends"))


@pytest.mark.django_db
def test_administrator_cannot_open_foreign_drafts(client, owner):  # noqa: F811
    version = Version.objects.create(
        talk=Talk.objects.create(owner=owner), title="Privat", source_name="a.pdf", state=Version.State.READY
    )
    client.force_login(account("boss@social.example", is_staff=True))
    assert "Privat" in html(client.get("/verwaltung/"))
    assert client.get(f"/entwurf/{version.pk}/").status_code == 404
    assert client.get(f"/entwurf/{version.pk}/bild/1.png").status_code == 404


@pytest.mark.django_db
def test_role_is_granted_and_revoked_by_command(owner):  # noqa: F811
    for args, expected in (((), True), (("--remove",), False)):
        call_command("set_admin", owner.username, *args)
        owner.refresh_from_db()
        assert owner.is_staff is expected
    with pytest.raises(CommandError):
        call_command("set_admin", "nobody@social.example")


@pytest.mark.django_db
def test_import_does_not_bring_back_a_deleted_talk(owner, archive, processed):  # noqa: F811
    directory = archive(entry("1"))
    run(directory)
    publishing.delete_talk(Talk.objects.get())
    assert "deleted" in str(run(directory))
    assert not Talk.objects.exists() and DeletedOrigin.objects.count() == 1


@pytest.mark.django_db
def test_discarded_imported_draft_stays_away(owner, archive, processed):  # noqa: F811
    directory = archive(entry("1"))
    run(directory)
    publishing.discard(Version.objects.get())
    assert "deleted" in str(run(directory))
    assert not Talk.objects.exists()
