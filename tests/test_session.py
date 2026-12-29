"""Signed in until logout, with one consent for like, boost and reply."""

# ruff: noqa: F811 - fixtures imported from test_pages

import os
import time
from datetime import timedelta

import pytest
from django.conf import settings as django_settings
from django.contrib.sessions.models import Session
from django.utils import timezone

from apps.talks.models import SlidePost
from tests.fakemasto import FakeFediverse
from tests.test_pages import files, owner, talk  # noqa: F401 - fixtures

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fedi_settings(settings, tmp_path):
    settings.FEDI_ALLOW_LOOPBACK = True
    settings.ACTION_TOKEN_DIR = tmp_path / "tokens"
    settings.PUBLIC_ORIGIN = "http://localhost:8000"


@pytest.fixture
def fedi():
    with FakeFediverse() as fediverse:
        yield fediverse


@pytest.fixture
def scene(client, talk, fedi):
    """Sam on their own server, a talk announced by Lea on another one."""
    origin = fedi.add_server(accounts=["lea"])
    home = fedi.add_server(accounts=["sam"])
    talk.status_base, talk.status_uri = origin.base, origin.post("lea", "Talk")
    talk.status_id = origin.local_id(talk.status_uri)
    talk.save()
    return talk, home, fedi.posts[talk.status_uri]


def react(client, talk, home, action):
    """Click the button; follow the consent screen of the home server if asked."""
    response = client.post(f"/p/{talk.pk}/reaktion/", {"action": action})
    if not response.url.startswith(home.base):
        return False
    client.get("/oauth/callback", home.approve(response.url))
    return True


def connect(client, home):
    """First like of a visitor: name the account and agree on the home server."""
    response = client.post("/login/", {"account": home.handle("sam"), "need": "like"})
    client.get("/oauth/callback", home.approve(response.url))


def token_file():
    (path,) = django_settings.ACTION_TOKEN_DIR.iterdir()
    return path


def test_one_consent_covers_like_boost_and_reply(client, scene):
    talk, home, post = scene
    connect(client, home)
    assert not react(client, talk, home, "like")
    old = time.time() - 30 * 24 * 3600
    os.utime(token_file(), (old, old))  # a month later
    assert not react(client, talk, home, "boost")
    response = client.post(f"/p/{talk.pk}/v/1/s/1/antworten/", {"text": "Frage"})
    assert not response.url.startswith(home.base)
    assert post.favourites and post.boosts
    assert [p.author for p in home.fediverse.posts.values() if p.reply_to == post.uri] == ["sam"]


def test_token_revoked_at_home_server_asks_again(client, scene):
    talk, home, post = scene
    connect(client, home)
    react(client, talk, home, "like")
    home.tokens.clear()
    assert react(client, talk, home, "boost")
    assert not react(client, talk, home, "boost")
    assert post.boosts


def test_logout_revokes(client, scene):
    talk, home, _post = scene
    connect(client, home)
    react(client, talk, home, "like")
    client.post("/logout/")
    assert home.tokens == {}
    assert list(django_settings.ACTION_TOKEN_DIR.iterdir()) == []


def test_use_renews_session_and_cookie(client, owner):
    client.force_login(owner)
    session = client.session
    session["identity"] = {"acct": owner.username, "url": "https://social.example/@lea", "name": "Lea"}
    session["seen"] = "2000-01-01"
    session.save()
    Session.objects.update(expire_date=timezone.now() + timedelta(days=1))
    response = client.get("/")
    assert response.cookies["sessionid"]["max-age"] == 400 * 24 * 3600
    assert Session.objects.get().expire_date > timezone.now() + timedelta(days=399)
    assert "sessionid" not in client.get("/").cookies  # only once a day


def test_new_comment_goes_to_announcement_without_slide_link(client, scene, fedi):
    talk, home, post = scene
    picture = post.server.post("lea", "Slide", reply_to=talk.status_uri)
    SlidePost.objects.create(slide=talk.current.slides.get(position=1), kind="image", uri=picture)
    connect(client, home)
    react(client, talk, home, "like")
    client.post(f"/p/{talk.pk}/v/1/s/1/antworten/", {"text": "Frage"})
    (sent,) = [p for p in fedi.posts.values() if p.author == "sam"]
    assert sent.reply_to == post.uri
    assert "/s/1/" not in sent.content
    assert SlidePost.objects.count() == 1
