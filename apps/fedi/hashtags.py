"""Public posts under one hashtag, read anonymously from several servers. Nothing is stored."""

import re
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from django.utils.translation import gettext as _

from . import conversation, http
from .errors import FediError

MAX_SERVERS = 3
MAX_POSTS = 100
MAX_KEY = 500  # like Hidden.value
PAGE_SIZE = 40  # the API's maximum; one page per server
TIMEOUT = 4.0  # per request
DEADLINE = 10.0  # all servers together
TAG = re.compile(r"\w{1,100}")


def _fetch(base: str, tag: str) -> tuple[list, str]:
    """One server's page and its account domain."""
    url = f"{base}/api/v1/timelines/tag/{quote(tag, safe='')}?limit={PAGE_SIZE}"
    data = http.get_json(url, timeout=TIMEOUT)
    if not isinstance(data, list):
        raise FediError(_("Der Server hat keine gültige Antwort geliefert."))
    return data[:PAGE_SIZE], conversation.account_domain(base)


def _fetch_all(bases: list[str], tag: str) -> list[tuple[str, list, str]]:
    """(base, statuses, domain) of every server that answered in time, in the given order."""
    pool = ThreadPoolExecutor(max_workers=MAX_SERVERS)
    futures = [(base, pool.submit(_fetch, base, tag)) for base in bases]
    done, _pending = wait([future for _base, future in futures], timeout=DEADLINE)
    pool.shutdown(wait=False, cancel_futures=True)
    pages = []
    for base, future in futures:
        if future not in done:
            continue
        try:
            pages.append((base, *future.result()))
        except FediError:
            pass
    return pages


def _full_acct(data: dict, domain: str) -> str:
    account = data.get("account")
    acct = account.get("acct") if isinstance(account, dict) else None
    if not isinstance(acct, str):
        return ""
    acct = acct[:500]  # as parse_status does
    return (acct if "@" in acct else f"{acct}@{domain}").lower()


def load(servers: list[str], tag: str, since: datetime) -> list[conversation.Post]:
    """The newest public posts with `#tag` since `since` (aware), oldest first.

    `servers` are base origins; only the first MAX_SERVERS distinct ones are asked.
    Failing servers are skipped; FediError if none answered. Likes and boosts are None
    unless the copy came from the post's own server. Authors with `noindex` are left out
    (only their own server says so).
    """
    if not TAG.fullmatch(tag) or all(c.isdecimal() or c == "_" for c in tag):
        raise FediError(_("Dieser Hashtag ist nicht zulässig."))
    bases = []
    for server in servers:
        try:
            bases.append(http.origin(server))
        except FediError:
            pass
    pages = _fetch_all(list(dict.fromkeys(bases))[:MAX_SERVERS], tag)
    if not pages:
        raise FediError(_("Die Beiträge zum Hashtag sind derzeit nicht verfügbar."))

    posts, own, noindex = {}, set(), set()
    latest = datetime.now(UTC) + timedelta(days=1)  # later dates are wrong and may not be printable
    for base, statuses, domain in pages:
        for data in statuses:
            if not isinstance(data, dict):
                continue
            account = data.get("account")
            if isinstance(account, dict) and account.get("noindex") is True:
                noindex.add(_full_acct(data, domain))
                continue
            if data.get("reblog") is not None or data.get("visibility") != "public":
                continue
            post = conversation.parse_status(data, domain)
            if post is None or not since <= post.created_at <= latest or post.uri in own:
                continue
            if len(post.uri) > MAX_KEY or len(post.acct) > MAX_KEY:  # it could not be hidden
                continue
            if http.origin(post.uri) == base:
                own.add(post.uri)
            elif post.uri in posts:
                continue
            else:
                post.favourites = post.boosts = None  # unreliable away from home
            posts[post.uri] = post
    visible = (post for post in posts.values() if post.acct.lower() not in noindex)
    return sorted(visible, key=lambda p: (p.created_at, p.uri))[-MAX_POSTS:]
