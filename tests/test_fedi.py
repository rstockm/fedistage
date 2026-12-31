import os
import socket
import ssl
import stat
import threading
import time

import pytest
from django.core.cache import cache

from apps.fedi import api, conversation, http, oauth, tokens
from apps.fedi.errors import FediError
from apps.fedi.models import OAuthClient
from tests.fakemasto import FakeFediverse

SCOPES = ["profile", "read:search", "write:favourites", "write:statuses", "write:media"]


@pytest.fixture(autouse=True)
def fedi_settings(settings, tmp_path):
    settings.FEDI_ALLOW_LOOPBACK = True
    settings.ACTION_TOKEN_DIR = tmp_path / "tokens"
    settings.PUBLIC_ORIGIN = "http://localhost:8000"
    cache.clear()
    return settings


@pytest.fixture
def fedi():
    with FakeFediverse() as fediverse:
        yield fediverse


def login(server, name, scopes=SCOPES):
    home = oauth.discover(oauth.parse_account(server.handle(name)))
    url, pending = oauth.start(home, scopes)
    callback = server.approve(url)
    return oauth.finish(pending, callback["code"], callback["state"])


# --- parsing ---


@pytest.mark.parametrize(
    "text",
    [
        "@lea@b.example",
        "lea@B.example",
        " acct:lea@b.example ",
        "https://b.example/@lea",
        "https://b.example/users/lea/",
        "b.example/@lea",
        "https://b.example/lea",  # Pixelfed
        "https://b.example/a/lea/video-channels",  # PeerTube
        "https://b.example/accounts/lea",
        "https://b.example/u/lea",  # Lemmy
        "https://b.example/profile/lea",  # Friendica
        "https://b.example/user/lea",  # NodeBB
    ],
)
def test_parse_account(text):
    assert oauth.parse_account(text) == oauth.Account("lea", "b.example")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "lea",
        "@lea@",
        "lea@localhost",
        "lea@10.0.0.1",
        "a b@b.example",
        "https://b.example/",
        "https://b.example/c/lea/videos",  # PeerTube channel
        "https://b.example/about/lea/more",
        "https://x@b.example/@lea",
        "ftp://b.example/@lea",
        "lea@b.example/path",
        "lea@b.example:22",
    ],
)
def test_parse_account_rejects(text):
    with pytest.raises(FediError):
        oauth.parse_account(text)


def test_html_becomes_plain_text():
    html = (
        "<p>Hi <a href='javascript:x'><span class='invisible'>https://</span>b.example</a><br>next</p>"
        "<script>alert(1)</script><p>&lt;b&gt; &amp;</p><img src=x onerror=alert(1)>"
    )
    assert conversation.html_to_text(html) == "Hi https://b.example\nnext\n\n<b> &"


# --- SSRF ---


@pytest.fixture
def no_connections(monkeypatch):
    attempts = []

    def connect(address, *args, **kwargs):
        attempts.append(address)
        raise OSError("blocked in tests")

    monkeypatch.setattr(socket, "create_connection", connect)
    return attempts


def resolving(monkeypatch, *addresses):
    def getaddrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, port)) for a in addresses]

    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)


@pytest.mark.parametrize(
    "address",
    [
        "10.0.0.1",
        "127.0.0.1",
        "169.254.169.254",
        "192.168.1.1",
        "100.64.0.1",
        "0.0.0.0",
        "224.0.0.1",
        "::1",
        "fe80::1",
        "fc00::1",
        "::ffff:10.0.0.1",
        "64:ff9b::a00:1",
        "2002:a00:1::1",
    ],
)
def test_private_addresses_are_rejected(monkeypatch, no_connections, address):
    resolving(monkeypatch, address)
    with pytest.raises(FediError):
        http.get_json("https://evil.example/")
    assert no_connections == []


def test_one_private_address_rejects_all(monkeypatch, no_connections):
    resolving(monkeypatch, "93.184.216.34", "10.0.0.1")
    with pytest.raises(FediError):
        http.get_json("https://evil.example/")
    assert no_connections == []


def test_connects_to_the_checked_address(monkeypatch, no_connections):
    resolving(monkeypatch, "93.184.216.34")
    with pytest.raises(FediError):
        http.get_json("https://good.example/")
    assert no_connections == [("93.184.216.34", 443)]


def test_tls_uses_the_host_name(monkeypatch):
    seen = []
    resolving(monkeypatch, "93.184.216.34")
    monkeypatch.setattr(socket, "create_connection", lambda *args, **kwargs: socket.socket())

    def wrap_socket(context, sock, *, server_hostname, **kwargs):
        sock.close()
        seen.append((server_hostname, context.check_hostname, context.verify_mode))
        raise OSError("stop")

    monkeypatch.setattr(ssl.SSLContext, "wrap_socket", wrap_socket)
    with pytest.raises(FediError):
        http.get_json("https://good.example/")
    assert seen == [("good.example", True, ssl.CERT_REQUIRED)]


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org/",
        "http://localhost:80/",
        "http://127.0.0.1/",
        "ftp://example.org/",
        "https://user@example.org/",
        "https://example.org/a b",
        "file:///etc/passwd",
    ],
)
def test_bad_urls_are_rejected(no_connections, url):
    with pytest.raises(FediError):
        http.get_json(url)
    assert no_connections == []


def test_loopback_needs_the_test_switch(settings, no_connections):
    settings.FEDI_ALLOW_LOOPBACK = False
    with pytest.raises(FediError):
        http.get_json("http://127.0.0.1:1234/")
    assert no_connections == []


def test_redirects(fedi):
    server = fedi.add_server(accounts=["lea"])
    server.redirects["/go"] = "/api/v2/instance"
    with pytest.raises(FediError) as error:
        http.get_json(server.base + "/go")
    assert error.value.status == 302
    assert http.get_json(server.base + "/go", max_redirects=2)["domain"] == server.domain
    server.redirects["/go"] = "http://10.0.0.1/"
    with pytest.raises(FediError):
        http.get_json(server.base + "/go", max_redirects=2)
    server.redirects["/go"] = "/go"
    server.requests.clear()
    with pytest.raises(FediError):
        http.get_json(server.base + "/go", max_redirects=2)
    assert len(server.requests) == 3


def test_size_and_time_limits(fedi):
    server = fedi.add_server()
    with pytest.raises(FediError):
        http.get_json(server.base + "/api/v2/instance", max_bytes=10)
    with socket.socket() as silent:
        silent.bind(("127.0.0.1", 0))
        silent.listen()
        done = threading.Event()

        def trickle():
            conn, _address = silent.accept()
            with conn:
                try:
                    conn.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
                    while not done.wait(0.1):
                        conn.sendall(b" ")
                except OSError:
                    pass

        thread = threading.Thread(target=trickle)
        thread.start()
        with pytest.raises(FediError):
            http.get_json(f"http://127.0.0.1:{silent.getsockname()[1]}/", timeout=0.5)
        done.set()
        thread.join()


# --- WebFinger and OAuth ---


def test_delegated_account_domain(fedi):
    web = fedi.add_server()
    api_host = fedi.add_server(accounts=["lea"])
    web.delegate(api_host)
    for domain in (web.domain, api_host.domain):
        home = oauth.discover(oauth.Account("lea", domain))
        assert (home.base, home.acct) == (api_host.base, f"lea@{web.domain}")


def test_foreign_domain_claim_is_rejected(fedi):
    victim = fedi.add_server(accounts=["lea"])
    attacker = fedi.add_server(accounts=["lea"])
    attacker.account_domain = victim.domain
    with pytest.raises(FediError):
        oauth.discover(oauth.Account("lea", attacker.domain))


@pytest.mark.django_db
def test_oauth_flow(fedi):
    server = fedi.add_server(accounts=["lea"])
    home = oauth.discover(oauth.parse_account(server.handle("lea")))
    assert home == oauth.Home(server.base, server.handle("lea"), f"{server.base}/users/lea")
    url, pending = oauth.start(home, ["write:favourites"])
    assert "scope=profile+write%3Afavourites&" in url
    callback = server.approve(url)
    grant = oauth.finish(pending, callback["code"], callback["state"])
    assert grant.scopes == ["profile", "write:favourites"]
    assert grant.identity == {
        "acct": server.handle("lea"),
        "url": f"{server.base}/@lea",
        "base": server.base,
        "name": "Lea",
    }
    client = OAuthClient.objects.get()
    assert client.redirect_uri == "http://localhost:8000/oauth/callback"
    assert client.scopes.split() == oauth.ALL_SCOPES
    oauth.revoke(server.base, grant.token)
    assert server.tokens == {}


@pytest.mark.django_db
def test_wrong_state_and_wrong_account(fedi):
    server = fedi.add_server(accounts=["lea", "eve"])
    home = oauth.discover(oauth.parse_account(server.handle("lea")))
    url, pending = oauth.start(home, ["profile"])
    callback = server.approve(url)
    with pytest.raises(FediError):
        oauth.finish(pending, callback["code"], "forged")
    with pytest.raises(FediError):
        oauth.finish({**pending, "created": 0}, callback["code"], callback["state"])
    assert server.tokens == {}
    with pytest.raises(FediError):  # PKCE
        oauth.finish({**pending, "verifier": "x" * 64}, callback["code"], callback["state"])

    server.authorize_as = "eve"
    url, pending = oauth.start(home, ["profile"])
    callback = server.approve(url)
    with pytest.raises(FediError):
        oauth.finish(pending, callback["code"], callback["state"])
    assert server.tokens == {}  # revoked


@pytest.mark.django_db
def test_profile_scope_fallback_and_new_redirect_uri(fedi, settings):
    server = fedi.add_server(accounts=["lea"])
    server.supports_profile = False
    grant = login(server, "lea", ["profile"])
    assert grant.scopes == ["read:accounts"]
    first = OAuthClient.objects.get().client_id
    login(server, "lea", ["profile"])
    assert OAuthClient.objects.get().client_id == first
    settings.PUBLIC_ORIGIN = "https://stage.example"
    home = oauth.discover(oauth.parse_account(server.handle("lea")))
    _url, pending = oauth.start(home, ["profile"])
    assert pending["redirect_uri"] == "https://stage.example/oauth/callback"
    assert OAuthClient.objects.get().client_id != first


# --- token files ---


def test_tokens(settings):
    key = tokens.store("secret", ["profile"], "http://127.0.0.1:1")
    path = settings.ACTION_TOKEN_DIR / key
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert tokens.load("../" + key) is None
    assert tokens.load(None) is None
    almost = time.time() - settings.ACTION_TOKEN_SECONDS + 60
    os.utime(path, (almost, almost))
    assert tokens.load(key) == ("secret", ["profile"])
    assert path.stat().st_mtime > almost + 3600  # use restarts the lifetime
    tokens.delete(key)
    tokens.delete(key)
    assert tokens.load(key) is None


@pytest.mark.django_db
@pytest.mark.parametrize("trigger", ["load", "store"])
def test_unused_token_is_deleted_and_revoked(fedi, settings, trigger):
    server = fedi.add_server(accounts=["lea"])
    grant = login(server, "lea")
    key = tokens.store(grant.token, grant.scopes, server.base)
    old = time.time() - settings.ACTION_TOKEN_SECONDS - 1
    os.utime(settings.ACTION_TOKEN_DIR / key, (old, old))
    if trigger == "load":
        assert tokens.load(key) is None
    else:
        tokens.store("other", [], server.base)
    assert not (settings.ACTION_TOKEN_DIR / key).exists()
    assert server.tokens == {}


# --- actions ---


@pytest.mark.django_db
def test_actions_across_servers(fedi, tmp_path):
    origin = fedi.add_server(accounts=["lea"])
    home = fedi.add_server(accounts=["sam"])
    talk = origin.post("lea", "Talk")
    grant = login(home, "sam")

    local = api.resolve(grant.identity["base"], grant.token, talk)
    api.favourite(home.base, grant.token, local, True)
    api.boost(home.base, grant.token, local, True)
    assert fedi.posts[talk].favourites == {(home, "sam")}
    api.favourite(home.base, grant.token, local, False)
    api.boost(home.base, grant.token, local, False)
    assert not fedi.posts[talk].favourites and not fedi.posts[talk].boosts

    image = tmp_path / "slide.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    home.async_media = True
    media = api.upload_image(home.base, grant.token, image, "Folie 1")
    args = {"reply_to": local, "media_ids": [media], "language": "de", "idempotency_key": "k1"}
    post = api.post(home.base, grant.token, "Hi <b>", **args)
    assert api.post(home.base, grant.token, "Hi <b>", **args).uri == post.uri
    assert (post.text, post.image_alt, post.acct) == ("Hi <b>", "Folie 1", home.handle("sam"))
    assert fedi.posts[post.uri].reply_to == talk
    assert len(fedi.posts) == 2

    with pytest.raises(FediError):
        api.resolve(home.base, grant.token, origin.base + "/users/lea/statuses/999")
    with pytest.raises(FediError):
        api.favourite(home.base, grant.token, "../1", True)
    with pytest.raises(FediError):
        api.favourite(home.base, "wrong", local, True)


# --- conversation ---


def test_conversation_over_three_servers(fedi):
    lea = fedi.add_server(accounts=["lea"])
    sam = fedi.add_server(accounts=["sam"])
    jo = fedi.add_server(accounts=["jo"])
    main = lea.post("lea", "Talk")
    slide = lea.post("lea", "Slide", reply_to=main)
    question = sam.post("sam", "Question?", reply_to=slide)
    answer = lea.post("lea", "Yes", reply_to=question)
    followup = sam.post("sam", "I see", reply_to=answer)
    second = jo.post("jo", "From the yard too", reply_to=question)
    late = jo.post("jo", "Great talk", reply_to=main)
    hidden = sam.post("sam", "quiet", reply_to=main, visibility="unlisted")
    orphan = jo.post("jo", "reply to quiet", reply_to=hidden)
    jo.post("jo", "followers only", reply_to=main, visibility="private")

    jo.like("jo", question)  # known to jo's server and sam's server only
    sam.like("sam", answer)
    lea.like("lea", second)
    sam.like("sam", main)
    jo.boost("jo", main)

    result = conversation.load(lea.base, lea.local_id(main))
    assert result.root.uri == main
    assert (result.root.favourites, result.root.boosts, result.root.depth) == (1, 1, 0)
    assert [(r.uri, r.depth) for r in result.replies] == [
        (slide, 1),
        (question, 2),
        (answer, 3),
        (followup, 4),
        (second, 3),
        (late, 1),
        (orphan, 1),
    ]
    by_uri = {r.uri: r for r in result.replies}
    assert {u: by_uri[u].favourites for u in (question, answer, second, followup)} == {
        question: 1,  # asked at sam's server
        answer: 1,  # lea's own server, from context
        second: 1,  # asked at jo's server
        followup: 0,
    }
    assert by_uri[second].parent_uri == question
    assert by_uri[second].parent_acct == sam.handle("sam")
    assert by_uri[slide].acct == lea.handle("lea")
    assert (by_uri[orphan].parent_uri, by_uri[orphan].parent_acct) == ("", "")
    # No count requests for posts of the origin server.
    assert [p for _m, p in lea.requests if p.startswith("/api/v1/statuses/")] == [
        f"/api/v1/statuses/{lea.local_id(main)}",
        f"/api/v1/statuses/{lea.local_id(main)}/context",
    ]

    before = len(sam.requests) + len(jo.requests)
    again = conversation.load(lea.base, lea.local_id(main))
    assert len(sam.requests) + len(jo.requests) == before  # cached
    assert [r.favourites for r in again.replies] == [r.favourites for r in result.replies]


def test_unreachable_origin_and_fetch_limit(fedi, monkeypatch):
    lea = fedi.add_server(accounts=["lea"])
    sam = fedi.add_server(accounts=["sam"])
    main = lea.post("lea", "Talk")
    for number in range(4):
        sam.post("sam", str(number), reply_to=main)
    monkeypatch.setattr(conversation, "MAX_COUNT_FETCHES", 2)
    replies = conversation.load(lea.base, lea.local_id(main)).replies
    assert [r.favourites for r in replies] == [0, 0, None, None]
    cache.clear()
    sam.close()
    replies = conversation.load(lea.base, lea.local_id(main)).replies
    assert [(r.favourites, r.boosts) for r in replies] == [(None, None)] * 4


def test_foreign_count_with_other_uri_is_ignored(fedi):
    lea = fedi.add_server(accounts=["lea"])
    sam = fedi.add_server(accounts=["sam"])
    main = lea.post("lea", "Talk")
    reply = sam.post("sam", "x", reply_to=main)
    other = sam.post("sam", "other")
    sam.redirects[f"/api/v1/statuses/{fedi.posts[reply].number}"] = (
        f"/api/v1/statuses/{fedi.posts[other].number}"
    )
    assert conversation.load(lea.base, lea.local_id(main)).replies[0].favourites is None


def test_non_public_root(fedi):
    lea = fedi.add_server(accounts=["lea"])
    main = lea.post("lea", "quiet", visibility="unlisted")
    with pytest.raises(FediError):
        conversation.load(lea.base, lea.local_id(main))
