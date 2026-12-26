"""Outbound HTTP for untrusted, user- or federation-supplied URLs (SSRF hardened).

Only https to globally routable addresses; the connection goes to exactly the address
that was checked. No proxy environment, no redirects unless explicitly requested,
bounded response size and total time. Headers and tokens are never logged.
"""

import http.client
import ipaddress
import json
import secrets
import socket
import ssl
import threading
from dataclasses import dataclass
from urllib.parse import urlencode, urljoin, urlsplit

from django.conf import settings
from django.utils.translation import gettext as _

from .errors import FediError

USER_AGENT = "FediStage"
MAX_BYTES = 4 * 1024 * 1024
TIMEOUT = 15.0
_GLOBAL_V6 = ipaddress.ip_network("2000::/3")


@dataclass
class Response:
    status: int
    body: bytes

    def json(self):
        try:
            return json.loads(self.body)
        except (ValueError, RecursionError):
            raise FediError(_("Der Server hat keine gültige Antwort geliefert.")) from None


@dataclass(frozen=True)
class Target:
    scheme: str
    host: str
    port: int
    path: str

    @property
    def origin(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        default = 443 if self.scheme == "https" else 80
        return f"{self.scheme}://{host}" + ("" if self.port == default else f":{self.port}")


def check_url(url: str) -> Target:
    """Syntax and scheme check. Addresses are checked when connecting."""
    invalid = FediError(_("Diese Adresse ist nicht zulässig."))
    if not isinstance(url, str) or len(url) > 2000 or any(c <= " " or c == "\\" for c in url):
        raise invalid
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").encode("idna").decode("ascii")
        port = parts.port
    except ValueError:
        raise invalid from None
    if not host or parts.username is not None or parts.password is not None:
        raise invalid
    if parts.scheme == "https":
        port = 443 if port is None else port
    elif not (parts.scheme == "http" and settings.FEDI_ALLOW_LOOPBACK and host == "127.0.0.1" and port):
        raise invalid
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    return Target(parts.scheme, host, port, path)


def origin(url: str) -> str:
    return check_url(url).origin


def is_public_address(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    if ip.version == 6:
        # Excludes mapped, NAT64 and other special ranges; 6to4 and Teredo embed IPv4 addresses.
        if ip not in _GLOBAL_V6 or ip.sixtofour or ip.teredo:
            return False
    return ip.is_global and not ip.is_multicast and not ip.is_reserved


def _addresses(target: Target) -> list[str]:
    if target.scheme == "http":  # only possible for loopback test servers, see check_url
        return ["127.0.0.1"]
    try:
        infos = socket.getaddrinfo(target.host, target.port, type=socket.SOCK_STREAM)
        addresses = list(dict.fromkeys(info[4][0] for info in infos))
        public = bool(addresses) and all(is_public_address(a) for a in addresses)
    except (OSError, ValueError):
        raise FediError(_("Der Server %(host)s wurde nicht gefunden.") % {"host": target.host}) from None
    if not public:
        raise FediError(_("Diese Adresse ist nicht zulässig."))
    return addresses


class _Pinned:
    """Mixin: connect to the vetted addresses, never resolve the name again."""

    def connect(self):
        error = OSError("no address")
        for address in self.addresses[:4]:
            try:
                sock = socket.create_connection((address, self.port), self.timeout)
                break
            except OSError as exc:
                error = exc
        else:
            raise error
        self.raw_socket = sock
        if isinstance(self, http.client.HTTPSConnection):
            # wrap_socket detaches the plain socket: hand over before the handshake.
            sock = self.tls.wrap_socket(sock, server_hostname=self.host, do_handshake_on_connect=False)
            self.sock = self.raw_socket = sock
            sock.do_handshake()
        self.sock = self.raw_socket = sock
        if self.expired.is_set():
            raise TimeoutError


class _HTTP(_Pinned, http.client.HTTPConnection):
    pass


class _HTTPS(_Pinned, http.client.HTTPSConnection):
    pass


def _exchange(target, method, body, headers, timeout, max_bytes):
    addresses = _addresses(target)
    if target.scheme == "https":
        context = ssl.create_default_context()
        conn = _HTTPS(target.host, target.port, timeout=timeout, context=context)
        conn.tls = context
    else:
        conn = _HTTP(target.host, target.port, timeout=timeout)
    conn.addresses = addresses
    conn.raw_socket = None
    conn.expired = expired = threading.Event()

    def abort():
        # Socket timeouts apply per read; this bounds the total time against trickling servers.
        expired.set()
        if conn.raw_socket is not None:
            try:
                conn.raw_socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    timer = threading.Timer(timeout, abort)
    timer.daemon = True
    timer.start()
    try:
        conn.request(method, target.path, body=body, headers=headers)
        response = conn.getresponse()
        data = bytearray()
        while len(data) <= max_bytes and not expired.is_set():
            chunk = response.read1(65536)
            if not chunk:
                break
            data += chunk
        if expired.is_set():
            raise TimeoutError
        if len(data) > max_bytes:
            raise FediError(_("Die Antwort des Servers ist zu groß."))
        if response.length:  # connection closed before Content-Length was reached
            raise FediError(_("Der Server %(host)s ist nicht erreichbar.") % {"host": target.host})
        return response.status, response.getheader("Location"), bytes(data)
    except (OSError, http.client.HTTPException, ValueError):
        # "from None": library messages may quote header values, including tokens.
        raise FediError(_("Der Server %(host)s ist nicht erreichbar.") % {"host": target.host}) from None
    finally:
        timer.cancel()
        conn.close()


def _multipart(fields: dict, files: dict) -> tuple[bytes, str]:
    boundary = "fedistage" + secrets.token_hex(16)
    body = bytearray()
    for name, value in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
        body += str(value).encode() + b"\r\n"
    for name, (filename, content_type, content) in files.items():
        body += (
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode()
        body += content + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def request(
    method: str,
    url: str,
    *,
    token: str | None = None,
    form: dict | None = None,
    files: dict | None = None,
    headers: dict | None = None,
    timeout: float = TIMEOUT,
    max_bytes: int = MAX_BYTES,
    max_redirects: int = 0,
) -> Response:
    """Perform one request. Lists in `form` become `name[]`; `files` switches to multipart.

    Redirects are only followed for anonymous GETs (WebFinger); every hop is checked again.
    Any status other than 2xx raises FediError with `.status`.
    """
    send = {"Accept": "application/json", "User-Agent": USER_AGENT, **(headers or {})}
    if token:
        send["Authorization"] = f"Bearer {token}"
    body = None
    if files is not None:
        body, send["Content-Type"] = _multipart(form or {}, files)
    elif form is not None:
        pairs = []
        for key, value in form.items():
            if isinstance(value, (list, tuple)):
                pairs += [(f"{key}[]", item) for item in value]
            elif value is not None:
                pairs.append((key, value))
        body = urlencode(pairs).encode()
        send["Content-Type"] = "application/x-www-form-urlencoded"
    elif method == "POST":
        body = b""

    if method != "GET" or token:
        max_redirects = 0
    target = check_url(url)
    for hop in range(max_redirects + 1):
        status, location, data = _exchange(target, method, body, send, timeout, max_bytes)
        if 200 <= status < 300:
            return Response(status, data)
        if status in (301, 302, 303, 307, 308) and location and hop < max_redirects:
            target = check_url(urljoin(target.origin + target.path, location))
            continue
        if status == 429:
            message = _("Der Server %(host)s bittet um eine Pause. Bitte später erneut versuchen.")
        elif status in (401, 403):
            message = _("Der Server %(host)s hat den Zugriff abgelehnt.")
        else:
            message = _("Der Server %(host)s meldet einen Fehler.")
        raise FediError(message % {"host": target.host}, status=status)
    raise AssertionError("unreachable")


def get_json(url: str, **kwargs):
    return request("GET", url, **kwargs).json()
