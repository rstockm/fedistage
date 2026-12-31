"""Sign-in with an existing Fediverse account: WebFinger and OAuth code flow with PKCE."""

import base64
import hashlib
import re
import secrets
import time
from dataclasses import dataclass
from urllib.parse import unquote, urlencode, urlsplit

from django.conf import settings
from django.utils.translation import gettext as _

from . import http
from .errors import FediError
from .models import OAuthClient

ALL_SCOPES = ["profile", "read:accounts", "read:search", "write:favourites", "write:statuses", "write:media"]
PENDING_SECONDS = 600

# What differs from Mastodon, by the software name in NodeInfo.
READ_ONLY = {"pixelfed"}  # knows only coarse scopes; `read` proves the identity, nothing more is asked
NO_PROFILE = {"akkoma", "pleroma", "friendica"}  # accept the scope `profile`, but do not honour it
NO_OAUTH = {"peertube", "lemmy", "misskey", "loops"}  # no OAuth for us, or only with a password
BROAD_CONSENT = {"sharkey"}  # asks for all registered scopes even if only the identity is needed

_USERNAME = re.compile(r"[A-Za-z0-9_]+([.-]+[A-Za-z0-9_]+)*")
_DOMAIN = re.compile(r"([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]")


@dataclass(frozen=True)
class Account:
    username: str
    domain: str


@dataclass(frozen=True)
class Home:
    base: str  # origin of the home server API
    acct: str  # name@domain
    actor_url: str


@dataclass(frozen=True)
class Grant:
    token: str
    scopes: list[str]
    identity: dict


class NoOAuth(FediError):
    """The home service cannot confirm this through OAuth."""

    def __init__(self):
        super().__init__(
            _("Dein Dienst lässt das von FediStage aus nicht zu. Vorträge hochladen kannst du trotzdem.")
        )


def _invalid_account() -> FediError:
    return FediError(_("Bitte gib ein Konto wie @name@server.example oder einen Profillink an."))


def _domain(value: str) -> str:
    try:
        value = value.rstrip(".").lower().encode("idna").decode("ascii")
    except UnicodeError:
        raise _invalid_account() from None
    if _DOMAIN.fullmatch(value):
        return value
    if settings.FEDI_ALLOW_LOOPBACK and re.fullmatch(r"127\.0\.0\.1:\d{1,5}", value):
        return value
    raise _invalid_account()


def parse_account(text: str) -> Account:
    text = (text or "").strip()
    if len(text) > 500:
        raise _invalid_account()
    if "://" in text or "/" in text:
        url = text if "://" in text else "https://" + text
        try:
            parts = urlsplit(url)
        except ValueError:
            raise _invalid_account() from None
        if parts.scheme not in ("https", "http") or "@" in parts.netloc:
            raise _invalid_account()
        # Also /name (Pixelfed), /a/name/video-channels (PeerTube), /u/, /profile/ and /user/.
        match = re.fullmatch(
            r"/(?:@|(?:users?|accounts|a|u|profile)/)?([^/]+)(?:/video-channels|/videos)?/?",
            unquote(parts.path),
        )
        if not match:
            raise _invalid_account()
        username, _sep, domain = match[1].partition("@")
        domain = domain or parts.netloc
    else:
        text = text.removeprefix("acct:").removeprefix("@")
        username, _sep, domain = text.partition("@")
    if not _USERNAME.fullmatch(username):
        raise _invalid_account()
    return Account(username, _domain(domain))


def _origin_of(domain: str) -> str:
    scheme = "http" if domain.startswith("127.0.0.1:") else "https"
    return http.origin(f"{scheme}://{domain}")


def _webfinger(origin: str, account: Account) -> tuple[Account, str]:
    """Return the account named by the server (subject) and its actor URL."""
    query = urlencode({"resource": f"acct:{account.username}@{account.domain}"})
    unknown = FediError(_("Dieses Konto wurde nicht gefunden."))
    try:
        data = http.get_json(f"{origin}/.well-known/webfinger?{query}", max_redirects=2, max_bytes=256 * 1024)
    except FediError as exc:
        if exc.status == 404:
            raise unknown from None
        raise
    try:
        subject = data["subject"]
        actor = next(
            link["href"]
            for link in data["links"]
            if link.get("rel") == "self"
            and (
                link.get("type") == "application/activity+json"
                or str(link.get("type")).startswith("application/ld+json")
            )
        )
        if not subject.startswith("acct:"):
            raise unknown
        username, _sep, domain = subject[5:].partition("@")
    except (KeyError, TypeError, AttributeError, StopIteration):
        raise unknown from None
    if not _USERNAME.fullmatch(username) or username.lower() != account.username.lower():
        raise unknown
    http.check_url(actor)
    return Account(username, _domain(domain)), actor


def discover(account: Account) -> Home:
    """Find the home server. The account domain may delegate to another API host."""
    named, actor = _webfinger(_origin_of(account.domain), account)
    base = http.origin(actor)
    mismatch = FediError(_("Die Angaben der Server zu diesem Konto passen nicht zusammen."))
    # A server may not claim a name in a foreign domain: that domain has to agree ...
    if named.domain != account.domain:
        confirmed, other_actor = _webfinger(_origin_of(named.domain), named)
        if confirmed.domain != named.domain or other_actor != actor:
            raise mismatch
    # ... and so does the home server, if it is a different host than the account domain.
    api_host = urlsplit(base).netloc
    if api_host != named.domain:
        confirmed, other_actor = _webfinger(base, Account(named.username, api_host))
        if confirmed.domain != named.domain or other_actor != actor:
            raise mismatch
    return Home(base=base, acct=f"{named.username}@{named.domain}", actor_url=actor)


def _redirect_uri() -> str:
    return settings.PUBLIC_ORIGIN + "/oauth/callback"


def software(base: str) -> str | None:
    """Lower-case name of the server software from NodeInfo; empty if not given, None during an outage."""
    try:
        links = http.get_json(base + "/.well-known/nodeinfo", timeout=5, max_bytes=64 * 1024)["links"]
        url = next(
            link["href"]
            for link in links
            if str(link.get("rel")).startswith("http://nodeinfo.diaspora.software/ns/schema/")
        )
        return str(http.get_json(url, timeout=5, max_bytes=256 * 1024)["software"]["name"]).lower()
    except FediError as exc:
        return "" if exc.status and exc.status < 500 and exc.status != 429 else None
    except (KeyError, TypeError, AttributeError, StopIteration):
        return ""


def _register(base: str, name: str | None) -> OAuthClient:
    redirect_uri = _redirect_uri()
    if name in READ_ONLY:
        scopes = ["read"]
    elif name in NO_PROFILE:
        scopes = [s for s in ALL_SCOPES if s != "profile"]
    else:
        scopes = ALL_SCOPES
    client = OAuthClient.objects.filter(base=base).first()
    if client and client.redirect_uri == redirect_uri:
        if scopes == ALL_SCOPES or client.scopes.split() == scopes:
            return client

    def create(scopes):
        form = {
            "client_name": "FediStage",
            "redirect_uris": redirect_uri,
            "scopes": " ".join(scopes),
            "website": settings.PUBLIC_ORIGIN,
        }
        return http.request("POST", base + "/api/v1/apps", form=form)

    try:
        try:
            response = create(scopes)
        except FediError as exc:
            if exc.status not in (400, 422) or "profile" not in scopes:
                raise
            scopes = [s for s in ALL_SCOPES if s != "profile"]  # Mastodon < 4.3
            response = create(scopes)
    except FediError as exc:
        # Refused or unknown address: no such interface. Outages and rate limits stay errors.
        if exc.status and exc.status < 500 and exc.status != 429:
            raise NoOAuth from None
        raise
    try:
        data = response.json()
        credentials = {"client_id": str(data["client_id"]), "client_secret": str(data["client_secret"])}
    except (FediError, KeyError, TypeError):
        raise NoOAuth from None
    client, _created = OAuthClient.objects.update_or_create(
        base=base, defaults={**credentials, "redirect_uri": redirect_uri, "scopes": " ".join(scopes)}
    )
    return client


def start(home: Home, scopes: list[str]) -> tuple[str, dict]:
    """Authorization URL and the data to keep in the session until the callback.

    Raises NoOAuth if the home service cannot confirm these scopes this way.
    """
    name = software(home.base)
    if name in NO_OAUTH or (name in BROAD_CONSENT and set(scopes) <= {"profile"}):
        raise NoOAuth
    client = _register(home.base, name)
    registered = client.scopes.split()
    wanted = ["profile", *scopes]  # identity check always needs the profile
    if "profile" not in registered:
        substitute = "read:accounts" if "read:accounts" in registered else "read"
        wanted = [substitute if s == "profile" else s for s in wanted]
    wanted = list(dict.fromkeys(wanted))
    if not set(wanted) <= set(registered):
        raise NoOAuth
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
    query = urlencode(
        {
            "response_type": "code",
            "client_id": client.client_id,
            "redirect_uri": client.redirect_uri,
            "scope": " ".join(wanted),
            "state": state,
            "code_challenge": challenge.decode(),
            "code_challenge_method": "S256",
        }
    )
    pending = {
        "base": home.base,
        "acct": home.acct,
        "actor_url": home.actor_url,
        "scopes": wanted,
        "state": state,
        "verifier": verifier,
        "client_id": client.client_id,
        "redirect_uri": client.redirect_uri,
        "created": time.time(),
    }
    return f"{home.base}/oauth/authorize?{query}", pending


def _identity(pending: dict, token: str) -> dict:
    base = pending["base"]
    data = http.get_json(base + "/api/v1/accounts/verify_credentials", token=token)
    username = pending["acct"].split("@")[0].lower()
    wrong = FediError(
        _("Angemeldet ist ein anderes Konto als %(acct)s. Bitte melde dich beim Server um.")
        % {"acct": pending["acct"]}
    )
    try:
        acct = data["acct"].lower()
        if data["username"].lower() != username or acct not in (username, pending["acct"].lower()):
            raise wrong
        if data.get("uri") and data["uri"] != pending["actor_url"]:
            raise wrong
        if http.origin(data["url"]) != base:
            raise wrong
        name = data.get("display_name") or data["username"]
        # The spelling of the service counts, not the typed one: it names the account here.
        spelled = f"{data['username']}@{pending['acct'].partition('@')[2]}"
        identity = {"acct": spelled, "url": data["url"], "base": base, "name": str(name)[:200]}
        avatar = str(data.get("avatar_static") or "")
        # Mastodon names its placeholder missing.png: then the initials say more.
        if avatar and len(avatar) <= 2000 and not avatar.endswith("/missing.png"):
            identity["avatar"] = avatar
        return identity
    except (KeyError, TypeError, AttributeError):
        raise wrong from None


def finish(pending: dict, code: str, state: str) -> Grant:
    """Redeem the code. The caller must drop `pending` from the session (single use)."""
    expired = FediError(_("Die Anmeldung ist abgelaufen oder ungültig. Bitte beginne erneut."))
    if (
        not pending
        or not code
        or not state
        or not secrets.compare_digest(str(state).encode(), pending["state"].encode())
        or time.time() - pending["created"] > PENDING_SECONDS
    ):
        raise expired
    base = pending["base"]
    client = OAuthClient.objects.filter(base=base, client_id=pending["client_id"]).first()
    if client is None:
        raise expired
    form = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": client.client_id,
        "client_secret": client.client_secret,
        "redirect_uri": pending["redirect_uri"],
        "code_verifier": pending["verifier"],
    }
    try:
        data = http.request("POST", base + "/oauth/token", form=form).json()
    except FediError as exc:
        if exc.status == 401:  # the server forgot our app: register again next time
            client.delete()
        raise
    try:
        token = data["access_token"]
        scopes = str(data.get("scope") or " ".join(pending["scopes"])).split()
    except (KeyError, TypeError, AttributeError):
        raise expired from None
    if not isinstance(token, str) or not re.fullmatch(r"[\x21-\x7e]{1,4096}", token):
        raise expired
    try:
        identity = _identity(pending, token)
    except FediError:
        revoke(base, token)
        raise
    return Grant(token=token, scopes=scopes, identity=identity)


def revoke(base: str, token: str) -> None:
    """Best effort; local deletion of the token does not depend on it."""
    client = OAuthClient.objects.filter(base=base).first()
    # Friendica deletes the tokens of everybody who uses our app there, not only this one.
    # Unknown during an outage: then rather leave the token to expire.
    if client is None or software(base) in ("friendica", None):
        return
    form = {"client_id": client.client_id, "client_secret": client.client_secret, "token": token}
    try:
        http.request("POST", base + "/oauth/revoke", form=form, timeout=5)
    except FediError:
        pass
