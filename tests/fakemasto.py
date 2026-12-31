"""In-process, Mastodon-like servers on 127.0.0.1 for tests (also browser tests).

    with FakeFediverse() as fedi:
        a = fedi.add_server(accounts=["lea"])
        b = fedi.add_server(accounts=["sam"])
        uri = a.post("lea", "Hello")
        b.post("sam", "Hi!", reply_to=uri)

The application needs FEDI_ALLOW_LOOPBACK. Every server knows every post (federation),
but, as in reality, a like or boost on a foreign post is only known to the liking
person's server and to the server of the post.
"""

import base64
import hashlib
import http.client
import itertools
import json
import re
import secrets
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from email import message_from_bytes
from email.policy import HTTP
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlencode, urlsplit

WITHOUT_OAUTH = {"peertube", "nodebb"}


@dataclass
class FakePost:
    server: "FakeServer"
    author: str
    number: str
    content: str
    visibility: str
    reply_to: str | None
    created_at: datetime
    media: list
    spoiler: str = ""
    favourites: set = field(default_factory=set)  # {(server, username)}
    boosts: set = field(default_factory=set)

    @property
    def uri(self):
        return f"{self.server.base}/users/{self.author}/statuses/{self.number}"

    @property
    def url(self):
        return f"{self.server.base}/@{self.author}/{self.number}"


class Reply(Exception):
    def __init__(self, status, data=None, location=None):
        self.status, self.data, self.location = status, data, location


class FakeFediverse:
    def __init__(self):
        self.servers = []
        self.posts = {}  # uri -> FakePost
        self.lock = threading.RLock()
        self.clock = itertools.count()
        self.started = False

    def add_server(self, accounts=()):
        server = FakeServer(self, len(self.servers) + 1, list(accounts))
        self.servers.append(server)
        if self.started:
            server.serve()
        return server

    def start(self):
        self.started = True
        for server in self.servers:
            server.serve()
        return self

    def stop(self):
        for server in self.servers:
            server.close()
        self.started = False

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()


class FakeServer:
    def __init__(self, fediverse, index, accounts):
        self.fediverse = fediverse
        self.accounts = accounts
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.httpd.daemon_threads = True
        self.httpd.fake = self
        self.domain = f"127.0.0.1:{self.httpd.server_address[1]}"
        self.base = f"http://{self.domain}"
        self.thread = None
        self.numbers = itertools.count(index * 1_000_000 + 1)
        self.foreign_ids = {}  # uri -> local ID of a federated post
        self.apps, self.codes, self.tokens, self.media, self.idempotency = {}, {}, {}, {}, {}
        self.requests = []  # (method, path)
        # Behaviour switches for tests
        self.authorize_as = accounts[0] if accounts else None  # None: the person declines
        self.supports_profile = True
        self.software = "mastodon"  # name in NodeInfo; some names change the behaviour below
        self.profiles = {}  # account name -> properties that replace those of the actor document
        self.echoes_subject = False  # ignore case and repeat the typed name, like PeerTube
        self.nodeinfo_status = None  # error status of NodeInfo
        self.profile_status = None  # error status of the actor document, e.g. 401
        self.async_media = False
        self.delegate_to = None  # account domain that redirects WebFinger to another server
        self.account_domain = self.domain
        self.redirects = {}  # path -> Location
        self.avatar = None  # None: Mastodon's placeholder
        self.noindex = set()  # local account names that do not want to be indexed
        self.tag_status = None  # error status of the tag timeline, e.g. 422

    def delegate(self, api_server):
        """Accounts of `api_server` get this server's domain (like LOCAL_DOMAIN/WEB_DOMAIN)."""
        self.delegate_to = api_server
        api_server.account_domain = self.domain

    def serve(self):
        if self.thread is None:
            self.thread = threading.Thread(target=self.httpd.serve_forever, args=(0.05,), daemon=True)
            self.thread.start()

    def close(self):
        if self.thread:
            self.httpd.shutdown()
            self.thread.join()
            self.thread = None
        self.httpd.server_close()

    def handle(self, name):
        return f"{name}@{self.account_domain}"

    # --- helpers to set up a conversation without HTTP ---

    def post(self, author, text, *, reply_to=None, visibility="public", html=None, media=(), spoiler=""):
        """Create a post and return its URI. `text` is escaped; `html` is delivered verbatim."""
        with self.fediverse.lock:
            content = html if html is not None else f"<p>{escape(text)}</p>"
            created = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=next(self.fediverse.clock))
            post = FakePost(
                self,
                author,
                str(next(self.numbers)),
                content,
                visibility,
                reply_to,
                created,
                list(media),
                spoiler,
            )
            self.fediverse.posts[post.uri] = post
            return post.uri

    def like(self, name, uri):
        self.fediverse.posts[uri].favourites.add((self, name))

    def boost(self, name, uri):
        self.fediverse.posts[uri].boosts.add((self, name))

    def local_id(self, uri):
        post = self.fediverse.posts[uri]
        if post.server is self:
            return post.number
        if uri not in self.foreign_ids:
            self.foreign_ids[uri] = str(next(self.numbers))
        return self.foreign_ids[uri]

    def approve(self, authorize_url):
        """Act as the browser on /oauth/authorize; returns the callback's query parameters."""
        parts = urlsplit(authorize_url)
        conn = http.client.HTTPConnection(parts.netloc, timeout=5)
        try:
            conn.request("GET", f"{parts.path}?{parts.query}")
            response = conn.getresponse()
            location = response.getheader("Location")
            if response.status != 302:
                raise AssertionError(f"authorize: {response.status} {response.read()!r}")
        finally:
            conn.close()
        return {k: v[0] for k, v in parse_qs(urlsplit(location).query).items()}

    # --- API ---

    def nodeinfo(self, path):
        if self.nodeinfo_status:
            raise Reply(self.nodeinfo_status, {"error": "Unavailable"})
        if path == "/.well-known/nodeinfo":
            rel = "http://nodeinfo.diaspora.software/ns/schema/2.0"
            return {"links": [{"rel": rel, "href": f"{self.base}/nodeinfo/2.0"}]}
        return {"version": "2.0", "software": {"name": self.software, "version": "1"}}

    def actor(self, name):
        if self.profile_status:
            raise Reply(self.profile_status, {"error": "Request not signed"})
        return {
            "id": f"{self.base}/users/{name}",
            "type": "Person",
            "preferredUsername": name,
            "name": name.title(),
            "url": [{"type": "Link", "href": f"{self.base}/a/{name}"}],
            "summary": None,
            **self.profiles.get(name, {}),
        }

    def find(self, local_id):
        for uri in self.fediverse.posts:
            if self.local_id(uri) == local_id:
                return self.fediverse.posts[uri]
        raise Reply(404, {"error": "Record not found"})

    def account_json(self, server, name, viewer):
        data = {
            "id": str(server.accounts.index(name) + 1) if name in server.accounts else "0",
            "username": name,
            "acct": name if server is viewer else f"{name}@{server.account_domain}",
            "display_name": name.title(),
            "url": f"{server.base}/@{name}",
            "uri": f"{server.base}/users/{name}",
            "avatar_static": server.avatar or f"{server.base}/avatars/original/missing.png",
        }
        if server is viewer and name in server.noindex:  # like Mastodon: local accounts only
            data["noindex"] = True
        return data

    def status_json(self, post, viewer=None):
        def known(reactions):
            if post.server is self:
                return len(reactions)
            return sum(1 for server, _name in reactions if server is self)

        parent = self.local_id(post.reply_to) if post.reply_to in self.fediverse.posts else None
        return {
            "id": self.local_id(post.uri),
            "uri": post.uri,
            "url": post.url,
            "created_at": post.created_at.isoformat().replace("+00:00", "Z"),
            "in_reply_to_id": parent,
            "visibility": post.visibility,
            "spoiler_text": post.spoiler,
            "content": post.content,
            "account": self.account_json(post.server, post.author, self),
            "media_attachments": post.media,
            "favourites_count": known(post.favourites),
            "reblogs_count": known(post.boosts),
            "favourited": (self, viewer) in post.favourites,
            "reblogged": (self, viewer) in post.boosts,
        }

    def user(self, headers, *scopes):
        token = headers.get("Authorization", "").removeprefix("Bearer ")
        if token not in self.tokens:
            raise Reply(401, {"error": "The access token is invalid"})
        name, granted = self.tokens[token]
        if not set(scopes) & set(granted):
            raise Reply(403, {"error": "This action is outside the authorized scopes"})
        return name

    def route(self, method, path, query, form, files, headers):
        parts = path.strip("/").split("/")
        if path in self.redirects:
            raise Reply(302, location=self.redirects[path])
        if path == "/.well-known/webfinger":
            return self.webfinger(query)
        if path in ("/.well-known/nodeinfo", "/nodeinfo/2.0"):
            return self.nodeinfo(path)
        if method == "GET" and parts[0] == "users" and len(parts) == 2 and parts[1] in self.accounts:
            return self.actor(parts[1])
        if (method, path) == ("GET", "/api/v2/instance"):
            return {"domain": self.account_domain, "title": "Fake", "version": "4.3.0"}
        if (method, path) == ("POST", "/api/v1/apps") and self.software not in WITHOUT_OAUTH:
            scopes = form["scopes"].split()
            if "profile" in scopes and not self.supports_profile:
                raise Reply(422, {"error": "Validation failed: Scopes doesn't match configured"})
            client_id, secret = secrets.token_hex(8), secrets.token_hex(16)
            self.apps[client_id] = {"secret": secret, "redirect_uri": form["redirect_uris"], "scopes": scopes}
            return {"client_id": client_id, "client_secret": secret}
        if (method, path) == ("GET", "/oauth/authorize"):
            return self.authorize(query)
        if (method, path) == ("POST", "/oauth/token"):
            return self.token(form)
        if (method, path) == ("POST", "/oauth/revoke"):
            app = self.apps.get(form.get("client_id"))
            if not app or app["secret"] != form.get("client_secret"):
                raise Reply(403, {"error": "unauthorized_client"})
            if self.software == "friendica":  # deletes the tokens of all people for this app
                self.tokens.clear()
            self.tokens.pop(form.get("token"), None)
            return {}
        if path == "/api/v1/accounts/verify_credentials":
            allowed = {"pixelfed": ["read"], "akkoma": ["read:accounts"], "friendica": ["read:accounts"]}
            name = self.user(headers, *allowed.get(self.software, ["profile", "read:accounts"]))
            data = self.account_json(self, name, self)
            if self.software == "pixelfed":
                del data["uri"]
                data["url"] = f"{self.base}/{name}"
            return data
        if (method, path) == ("GET", "/api/v1/accounts/lookup"):
            name = query.get("acct")
            if name not in self.accounts:
                raise Reply(404, {"error": "Record not found"})
            return self.account_json(self, name, self)
        if (method, path) == ("GET", "/api/v2/search"):
            self.user(headers, "read:search")
            posts = [p for p in self.fediverse.posts.values() if query.get("q") in (p.uri, p.url)]
            return {"accounts": [], "hashtags": [], "statuses": [self.status_json(p) for p in posts]}
        if (method, path) == ("POST", "/api/v2/media"):
            self.user(headers, "write:media")
            media_id = str(next(self.numbers))
            filename, content = files["file"]
            self.media[media_id] = {
                "id": media_id,
                "type": "image",
                "url": f"{self.base}/media/{media_id}/{filename}",
                "description": form.get("description"),
                "size": len(content),
            }
            if self.async_media:
                raise Reply(202, {**self.media[media_id], "url": None})
            return self.media[media_id]
        if method == "GET" and parts[:3] == ["api", "v1", "media"] and len(parts) == 4:
            self.user(headers, "write:media")
            if parts[3] not in self.media:
                raise Reply(404, {"error": "Record not found"})
            return self.media[parts[3]]
        if (method, path) == ("POST", "/api/v1/statuses"):
            return self.create_status(form, headers)
        if method == "GET" and parts[:4] == ["api", "v1", "timelines", "tag"] and len(parts) == 5:
            return self.tag_timeline(unquote(parts[4]), int(query.get("limit", 20)))
        if parts[:3] == ["api", "v1", "statuses"] and len(parts) in (4, 5):
            post = self.find(parts[3])
            if method == "GET" and len(parts) == 4:
                if post.visibility not in ("public", "unlisted"):
                    raise Reply(404, {"error": "Record not found"})
                return self.status_json(post)
            if method == "GET" and parts[4] == "context":
                return self.context(post)
            if method == "POST" and len(parts) == 5:
                return self.react(post, parts[4], headers)
        raise Reply(404, {"error": "Not found"})

    def webfinger(self, query):
        if self.delegate_to:
            location = f"{self.delegate_to.base}/.well-known/webfinger?{urlencode(query)}"
            raise Reply(302, location=location)
        name, _sep, domain = query.get("resource", "").removeprefix("acct:").partition("@")
        typed = name
        if self.echoes_subject:
            name = next((known for known in self.accounts if known.lower() == name.lower()), name)
        if name not in self.accounts or domain not in (self.domain, self.account_domain):
            raise Reply(404, {"error": "Not found"})
        return {
            "subject": f"acct:{typed}@{self.account_domain}",
            "links": [
                {"rel": "self", "type": "application/activity+json", "href": f"{self.base}/users/{name}"}
            ],
        }

    def authorize(self, query):
        app = self.apps.get(query.get("client_id"))
        scopes = query.get("scope", "").split()
        if (
            not app
            or app["redirect_uri"] != query.get("redirect_uri")
            or not set(scopes) <= set(app["scopes"])
        ):
            raise Reply(400, {"error": "invalid_request"})
        if query.get("code_challenge_method") != "S256" or not query.get("code_challenge"):
            raise Reply(400, {"error": "PKCE required"})
        if self.software == "pixelfed" and not set(scopes) <= {"read", "write", "follow", "push"}:
            result = {"error": "invalid_scope", "state": query.get("state", "")}
        elif self.authorize_as is None:
            result = {"error": "access_denied", "state": query.get("state", "")}
        else:
            code = secrets.token_urlsafe(16)
            self.codes[code] = (query, self.authorize_as, scopes)
            result = {"code": code, "state": query.get("state", "")}
        raise Reply(302, location=f"{app['redirect_uri']}?{urlencode(result)}")

    def token(self, form):
        app = self.apps.get(form.get("client_id"))
        if not app or app["secret"] != form.get("client_secret"):
            raise Reply(401, {"error": "invalid_client"})
        query, name, scopes = self.codes.pop(form.get("code"), (None, None, None))
        digest = hashlib.sha256(form.get("code_verifier", "").encode()).digest()
        if (
            query is None
            or query["client_id"] != form["client_id"]
            or query["redirect_uri"] != form.get("redirect_uri")
            or base64.urlsafe_b64encode(digest).rstrip(b"=").decode() != query["code_challenge"]
        ):
            raise Reply(400, {"error": "invalid_grant"})
        token = secrets.token_urlsafe(24)
        self.tokens[token] = (name, scopes)
        return {"access_token": token, "token_type": "Bearer", "scope": " ".join(scopes)}

    def create_status(self, form, headers):
        name = self.user(headers, "write:statuses")
        key = (name, headers.get("Idempotency-Key"))
        if key[1] and key in self.idempotency:
            return self.status_json(self.fediverse.posts[self.idempotency[key]], name)
        media = [self.media[m] for m in form.get("media_ids[]", [])]
        parent = self.find(form["in_reply_to_id"]).uri if form.get("in_reply_to_id") else None
        uri = self.post(
            name,
            form.get("status", ""),
            reply_to=parent,
            visibility=form.get("visibility", "public"),
            media=media,
        )
        if key[1]:
            self.idempotency[key] = uri
        return self.status_json(self.fediverse.posts[uri], name)

    def context(self, root):
        """Deliberately lenient: also lists non-public replies, so clients must filter."""
        found, known = [], {root.uri}
        for post in sorted(self.fediverse.posts.values(), key=lambda p: p.created_at):
            if post.reply_to in known:
                known.add(post.uri)
                found.append(self.status_json(post))
        return {"ancestors": [], "descendants": found}

    def tag_timeline(self, tag, limit):
        """Newest first. Lenient like `context`: clients must filter by visibility."""
        if self.tag_status:
            raise Reply(self.tag_status, {"error": "Tag timeline unavailable"})
        pattern = re.compile(rf"(?<![&\w])#{re.escape(tag)}(?!\w)", re.IGNORECASE)
        posts = sorted(self.fediverse.posts.values(), key=lambda p: p.created_at, reverse=True)
        return [self.status_json(p) for p in posts if pattern.search(p.content)][:limit]

    def react(self, post, action, headers):
        scope = "write:statuses" if action.endswith("reblog") else "write:favourites"
        name = self.user(headers, scope)
        actions = {
            "favourite": post.favourites.add,
            "unfavourite": post.favourites.discard,
            "reblog": post.boosts.add,
            "unreblog": post.boosts.discard,
        }
        if action not in actions:
            raise Reply(404, {"error": "Not found"})
        actions[action]((self, name))
        return self.status_json(post, name)


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _serve(self):
        fake = self.server.fake
        url = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        content_type = self.headers.get("Content-Type", "")
        form, files = {}, {}
        if content_type.startswith("application/x-www-form-urlencoded"):
            for key, values in parse_qs(body.decode()).items():
                form[key] = values if key.endswith("[]") else values[0]
        elif content_type.startswith("multipart/form-data"):
            message = message_from_bytes(f"Content-Type: {content_type}\r\n\r\n".encode() + body, policy=HTTP)
            for part in message.iter_parts():
                name = part.get_param("name", header="content-disposition")
                payload = part.get_payload(decode=True)
                if part.get_filename():
                    files[name] = (part.get_filename(), payload)
                else:
                    form[name] = payload.decode()
        status, location = 200, None
        with fake.fediverse.lock:
            fake.requests.append((self.command, url.path))
            try:
                data = fake.route(self.command, url.path, query, form, files, self.headers)
            except Reply as reply:
                status, data, location = reply.status, reply.data, reply.location
        payload = json.dumps(data).encode()
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = do_POST = _serve
