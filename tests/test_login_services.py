"""Sign-in for uploading with services that differ from Mastodon."""

# ruff: noqa: F811 - fixtures imported from test_session

import pytest
from django.contrib.auth import get_user_model

from apps.fedi import oauth, profile_code
from apps.fedi.errors import FediError
from apps.fedi.models import OAuthClient
from tests.test_pages import files, owner, talk  # noqa: F401 - fixtures
from tests.test_session import fedi, fedi_settings, scene  # noqa: F401 - fixtures

pytestmark = pytest.mark.django_db


def server_of(fedi, software, name="robin"):
    server = fedi.add_server(accounts=[name])
    server.software = software
    return server


def enter(client, server, name="robin", **data):
    return client.post("/login/", {"account": server.handle(name), "next": "/hochladen/", **data})


def code(client):
    return client.session["profile_code"]["proof"]["code"]


def signed_in(client):
    return "_auth_user_id" in client.session


@pytest.mark.parametrize("software", ["pixelfed", "akkoma", "friendica", "gotosocial"])
def test_oauth_services(client, fedi, settings, software):
    server = server_of(fedi, software)
    server.tokens["other"] = ("somebody", ["read"])
    response = enter(client, server)
    assert "write" not in response.url
    response = client.get("/oauth/callback", server.approve(response.url))
    assert response.url == "/hochladen/"
    assert client.session["identity"]["acct"] == server.handle("robin")
    assert client.get("/hochladen/").status_code == 200
    assert "token_key" not in client.session
    assert not settings.ACTION_TOKEN_DIR.exists() or not list(settings.ACTION_TOKEN_DIR.iterdir())
    assert "other" in server.tokens  # Friendica would sign out everybody


def test_unsuitable_registration_is_renewed(client, fedi):
    server = server_of(fedi, "mastodon")
    enter(client, server)
    first = OAuthClient.objects.get().client_id
    server.software = "akkoma"
    enter(client, server)
    second = OAuthClient.objects.get()
    assert second.client_id != first and "profile" not in second.scopes.split()
    enter(client, server)
    assert OAuthClient.objects.get().client_id == second.client_id


@pytest.mark.parametrize("software", ["peertube", "misskey", "loops", "sharkey", "nodebb"])
def test_profile_code(client, fedi, software):
    server = server_of(fedi, software)
    assert enter(client, server).url == "/login/code/"
    assert code(client) in client.get("/login/code/").content.decode()
    client.post("/login/code/")
    assert not signed_in(client)
    server.profiles["robin"] = {"summary": f"<p>Videos <b>{code(client)}</b></p>"}
    assert client.post("/login/code/").url == "/hochladen/"
    assert signed_in(client) and client.session["identity"]["url"] == f"{server.base}/a/robin"
    assert "profile_code" not in client.session  # single use


def test_code_in_a_profile_field(client, fedi):
    server = server_of(fedi, "misskey")
    enter(client, server)
    server.profiles["robin"] = {"attachment": [{"type": "PropertyValue", "name": "x", "value": code(client)}]}
    client.post("/login/code/")
    assert signed_in(client)


def test_code_of_another_browser_does_not_count(client, fedi):
    server = server_of(fedi, "peertube")
    enter(client, server)
    server.profiles["robin"] = {"summary": code(client)}
    other = type(client)()
    enter(other, server)
    other.post("/login/code/")
    assert not signed_in(other)


@pytest.mark.parametrize("change", [{"created": 0}, {"checks": profile_code.MAX_CHECKS}])
def test_expired_code(client, fedi, change):
    server = server_of(fedi, "peertube")
    enter(client, server)
    server.profiles["robin"] = {"summary": code(client)}
    session = client.session
    session["profile_code"]["proof"].update(change)
    session.save()
    assert client.post("/login/code/").url.startswith("/login/?")
    assert not signed_in(client) and "profile_code" not in client.session


def test_checks_are_counted_and_the_code_stays(client, fedi):
    server = server_of(fedi, "peertube")
    enter(client, server)
    first = code(client)
    client.post("/login/code/")
    enter(client, server)
    proof = client.session["profile_code"]["proof"]
    assert (proof["code"], proof["checks"]) == (first, 1)


@pytest.mark.parametrize("properties", [{"type": "Group"}, {"id": "https://b.example/users/robin"}])
def test_unusable_profiles_are_refused(client, fedi, properties):
    server = server_of(fedi, "peertube")
    server.profiles["robin"] = properties
    assert enter(client, server).status_code == 200
    assert "profile_code" not in client.session
    assert 'value="code"' not in enter(client, server).content.decode()  # would only fail again


def test_hidden_profile(fedi):
    server = server_of(fedi, "peertube")
    server.profile_status = 401
    with pytest.raises(FediError, match="nicht öffentlich"):
        profile_code.start(oauth.discover(oauth.parse_account(server.handle("robin"))))


def test_both_ways_lead_to_the_same_person(client, fedi):
    server = server_of(fedi, "mastodon")
    client.get("/oauth/callback", server.approve(enter(client, server).url))
    client.post("/logout/")
    enter(client, server, way="code")
    server.profiles["robin"] = {"summary": code(client)}
    client.post("/login/code/")
    assert signed_in(client)
    assert get_user_model().objects.get().username == server.handle("robin")


def test_code_is_offered_after_a_cancelled_confirmation(client, fedi):
    server = server_of(fedi, "mastodon")
    server.authorize_as = None
    response = client.get("/oauth/callback", server.approve(enter(client, server).url))
    page = client.get(response.url).content.decode()
    assert not signed_in(client)
    assert 'value="code"' in page and server.handle("robin") in page and "/hochladen/" in page
    assert 'value="code"' not in client.get("/login/").content.decode()  # offered once


def test_outage_is_an_error_not_a_missing_interface(client, fedi):
    server = server_of(fedi, "mastodon")
    handle = server.handle("robin")
    server.close()
    fedi.servers.remove(server)
    assert client.post("/login/", {"account": handle}).status_code == 200
    assert "profile_code" not in client.session


@pytest.mark.parametrize("software", ["peertube", "pixelfed"])
def test_reactions_are_refused_honestly(client, fedi, scene, software):
    talk, _home, post = scene
    server = server_of(fedi, software)
    response = enter(client, server)
    if software == "pixelfed":
        client.get("/oauth/callback", server.approve(response.url))
    else:
        server.profiles["robin"] = {"summary": code(client)}
        client.post("/login/code/")
    response = client.post(f"/p/{talk.pk}/reaktion/", {"action": "like"}, follow=True)
    assert "lässt das von FediStage aus nicht zu" in response.content.decode()
    assert response.redirect_chain[-1][0] == f"/p/{talk.pk}/"
    assert signed_in(client) and not post.favourites


@pytest.mark.parametrize("software", ["peertube", "pixelfed"])
def test_typed_spelling_does_not_make_a_second_person(client, fedi, software):
    server = server_of(fedi, software)
    server.echoes_subject = True
    for typed in ("robin", "Robin"):
        response = enter(client, server, typed)
        if software == "pixelfed":
            client.get("/oauth/callback", server.approve(response.url))
        else:
            server.profiles["robin"] = {"summary": code(client)}
            client.post("/login/code/")
        assert signed_in(client)
        client.post("/logout/")
    assert get_user_model().objects.get().username == server.handle("robin")


def test_no_revoke_while_the_software_is_unknown(client, fedi):
    server = server_of(fedi, "friendica")
    url = enter(client, server).url
    server.tokens["other"] = ("somebody", ["read"])
    server.nodeinfo_status = 503
    client.get("/oauth/callback", server.approve(url))
    assert signed_in(client) and "other" in server.tokens
