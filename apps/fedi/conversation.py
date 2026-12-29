"""The public conversation below a talk post, read anonymously."""

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit

from django.conf import settings
from django.core.cache import cache
from django.utils.translation import gettext as _

from . import http
from .errors import FediError

MAX_REPLIES = 500
MAX_COUNT_FETCHES = 60
COUNT_TIMEOUT = 4.0  # per request
COUNT_DEADLINE = 10.0  # all requests together
STATUS_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


@dataclass
class Post:
    id: str  # local to the server it was read from
    uri: str
    url: str
    acct: str  # name@domain
    name: str
    author_url: str
    text: str  # plain text, never HTML
    spoiler: str
    created_at: datetime
    favourites: int | None
    boosts: int | None
    depth: int = 0
    parent_uri: str = ""
    parent_acct: str = ""
    image_alt: str = ""
    avatar: str = ""  # picture address; empty for the service's placeholder


@dataclass
class Conversation:
    root: Post
    replies: list[Post]


class _Text(HTMLParser):
    BLOCKS = {"p", "div", "blockquote", "ul", "ol", "pre", "h1", "h2", "h3", "h4", "h5", "h6"}
    HIDDEN = {"script", "style", "template", "iframe", "svg", "math"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.HIDDEN:
            self.hidden += 1
        elif tag == "br":
            self.parts.append("\n")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag in self.BLOCKS:
            self.parts.append("\n\n")

    def handle_endtag(self, tag):
        if tag in self.HIDDEN:
            self.hidden = max(0, self.hidden - 1)
        elif tag in self.BLOCKS:
            self.parts.append("\n\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    parser = _Text()
    parser.feed(html[:100_000])
    parser.close()
    text = "".join(parser.parts).replace("\r", "")
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def safe_url(url) -> str:
    """The URL if it may be linked and fetched, else an empty string."""
    try:
        http.check_url(url)
    except FediError:
        return ""
    return url


def avatar_url(account: dict) -> str:
    """The account's picture, unless it is missing, unsafe or the service's placeholder."""
    url = safe_url(account.get("avatar_static"))
    return "" if url.endswith("/missing.png") else url


def _string(value, limit=500) -> str:
    return value[:limit] if isinstance(value, str) else ""


def _count(value) -> int | None:
    return value if type(value) is int and value >= 0 else None


def account_domain(base: str) -> str:
    """Domain part of local accounts; may differ from the API host."""
    key = "fedi:domain:" + hashlib.sha256(base.encode()).hexdigest()
    domain = cache.get(key)
    if domain is None:
        domain = urlsplit(base).netloc
        try:
            value = http.get_json(base + "/api/v2/instance", timeout=COUNT_TIMEOUT).get("domain")
            if isinstance(value, str) and re.fullmatch(r"[a-z0-9.-]+(:\d+)?", value.lower()):
                domain = value.lower()
        except (FediError, AttributeError):
            pass
        cache.set(key, domain, 3600)
    return domain


def parse_status(data, local_domain: str) -> Post | None:
    """Turn API JSON into a Post; None if essential fields are missing or unsafe."""
    try:
        account = data["account"]
        uri = safe_url(data["uri"])
        status_id = str(data["id"])
        created_at = datetime.fromisoformat(data["created_at"])
        acct = _string(account["acct"])
        if not uri or not acct or not STATUS_ID.fullmatch(status_id):
            return None
        if "@" not in acct:
            acct = f"{acct}@{local_domain}"
        images = [m for m in data.get("media_attachments") or [] if m.get("type") == "image"]
        return Post(
            id=status_id,
            uri=uri,
            url=safe_url(data.get("url")),
            acct=acct,
            name=_string(account.get("display_name")) or acct.split("@")[0],
            author_url=safe_url(account.get("url")),
            text=html_to_text(_string(data.get("content"), 100_000)),
            spoiler=_string(data.get("spoiler_text")),
            created_at=created_at if created_at.tzinfo else created_at.replace(tzinfo=UTC),
            favourites=_count(data.get("favourites_count")),
            boosts=_count(data.get("reblogs_count")),
            avatar=avatar_url(account),
            image_alt=_string(images[0].get("description"), 2000) if images else "",
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _same_origin(url: str, base: str) -> bool:
    return http.origin(url) == http.origin(base)


def _origin_counts(post: Post) -> tuple[int | None, int | None]:
    """Ask the post's own server: likes are only delivered there."""
    # Mastodon and GoToSocial carry the local ID in the URI, others only in the URL.
    source = post.uri if "/statuses/" in post.uri else post.url or post.uri
    local_id = urlsplit(source).path.rstrip("/").rsplit("/", 1)[-1]
    if not STATUS_ID.fullmatch(local_id):
        return None, None
    try:
        data = http.get_json(
            f"{http.origin(post.uri)}/api/v1/statuses/{local_id}", timeout=COUNT_TIMEOUT, max_bytes=512 * 1024
        )
    except FediError:
        return None, None
    if not isinstance(data, dict) or data.get("uri") != post.uri:
        return None, None
    return _count(data.get("favourites_count")), _count(data.get("reblogs_count"))


def _update_counts(base: str, posts: list[Post]) -> None:
    missing = {}
    for post in posts:
        if _same_origin(post.uri, base):
            continue  # the context already came from the post's own server
        post.favourites = post.boosts = None
        key = "fedi:counts:" + hashlib.sha256(post.uri.encode()).hexdigest()
        cached = cache.get(key)
        if cached is not None:
            post.favourites, post.boosts = cached
        elif len(missing) < MAX_COUNT_FETCHES:
            missing[key] = post
    if not missing:
        return
    pool = ThreadPoolExecutor(max_workers=8)
    futures = {pool.submit(_origin_counts, post): key for key, post in missing.items()}
    done, _pending = wait(futures, timeout=COUNT_DEADLINE)
    pool.shutdown(wait=False, cancel_futures=True)
    for future in done:
        key = futures[future]
        post = missing[key]
        post.favourites, post.boosts = future.result()
        cache.set(key, (post.favourites, post.boosts), settings.COMMENT_COUNT_CACHE_SECONDS)


def _tree(root: Post, descendants: list, domain: str) -> list[Post]:
    """Public replies in depth-first order, oldest first among siblings.

    A public reply below a hidden or missing post is kept under the nearest visible
    ancestor, without parent_uri/parent_acct.
    """
    posts, raw_parent, seen = {}, {}, {root.uri}
    for data in descendants:
        if not isinstance(data, dict):
            continue
        status_id = str(data.get("id"))
        raw_parent[status_id] = str(data.get("in_reply_to_id"))
        if data.get("visibility") != "public" or len(posts) >= MAX_REPLIES:
            continue
        post = parse_status(data, domain)
        if post and post.uri not in seen and post.id != root.id and post.id not in posts:
            seen.add(post.uri)
            posts[post.id] = post

    children = {}
    for post in posts.values():
        direct = ancestor = raw_parent[post.id]
        visited = {post.id}
        while ancestor != root.id and ancestor not in posts and ancestor in raw_parent:
            if ancestor in visited:
                break
            visited.add(ancestor)
            ancestor = raw_parent[ancestor]
        if ancestor not in posts:
            ancestor = root.id
        if ancestor == direct:
            parent = posts.get(ancestor, root)
            post.parent_uri, post.parent_acct = parent.uri, parent.acct
        children.setdefault(ancestor, []).append(post)

    ordered = []
    stack = [(root, 0)]
    while stack:
        post, depth = stack.pop()
        post.depth = depth
        if depth:
            ordered.append(post)
        kids = sorted(children.pop(post.id, []), key=lambda p: (p.created_at, p.uri), reverse=True)
        stack.extend((kid, depth + 1) for kid in kids)
    return ordered


def load(base: str, status_id: str, *, brief: bool = False) -> Conversation:
    """`brief` is for mere numbers: short timeouts, no counts from the replies' own servers."""
    limits = {"timeout": COUNT_TIMEOUT} if brief else {}
    base = http.origin(base)
    status_id = str(status_id)
    unavailable = FediError(_("Das Gespräch ist derzeit nicht verfügbar."))
    if not STATUS_ID.fullmatch(status_id):
        raise unavailable
    url = f"{base}/api/v1/statuses/{status_id}"
    data = http.get_json(url, **limits)
    domain = account_domain(base)
    root = parse_status(data, domain)
    if root is None or data.get("visibility") != "public":
        raise unavailable
    context = http.get_json(url + "/context", **limits)
    if not isinstance(context, dict) or not isinstance(context.get("descendants"), list):
        raise unavailable
    replies = _tree(root, context["descendants"], domain)
    if not brief:
        _update_counts(base, replies)
    return Conversation(root=root, replies=replies)
