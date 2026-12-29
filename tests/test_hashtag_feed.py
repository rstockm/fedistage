import socket
from datetime import UTC, datetime

import pytest
from django.core.cache import cache

from apps.fedi import hashtags, http
from apps.fedi.errors import FediError
from tests.fakemasto import FakeFediverse

SINCE = datetime(2025, 1, 1, tzinfo=UTC)


@pytest.fixture(autouse=True)
def loopback(settings):
    settings.FEDI_ALLOW_LOOPBACK = True
    cache.clear()


@pytest.fixture
def fedi():
    with FakeFediverse() as fediverse:
        yield fediverse


def test_merges_servers_oldest_first_without_duplicates(fedi):
    a, b = fedi.add_server(["lea"]), fedi.add_server(["sam"])
    first = a.post("lea", "one #40c3")
    second = b.post("sam", "two #40C3")
    a.post("lea", "other #40c3x")
    a.like("lea", first)
    a.boost("lea", second)
    b.like("sam", second)

    posts = hashtags.load([a.base, a.base + "/", b.base], "40c3", SINCE)

    assert [p.uri for p in posts] == [first, second]
    assert [p.acct for p in posts] == [a.handle("lea"), b.handle("sam")]
    # each copy comes from the post's own server, so its counts are complete
    assert [(p.favourites, p.boosts) for p in posts] == [(1, 0), (1, 1)]
    assert sum(path.startswith("/api/v1/timelines/tag/") for _m, path in a.requests) == 1


def test_counts_of_foreign_copies_are_unknown(fedi):
    a, b = fedi.add_server(["lea"]), fedi.add_server(["sam"])
    b.post("sam", "#talk")

    (post,) = hashtags.load([a.base], "talk", SINCE)

    assert (post.favourites, post.boosts) == (None, None)


def test_filters(fedi):
    a = fedi.add_server(["lea", "kim"])
    a.post("lea", "old #talk")
    since = fedi.posts[a.post("lea", "hidden #talk", visibility="unlisted")].created_at
    a.post("lea", "private #talk", visibility="private")
    a.post("kim", "no index #talk")
    a.noindex.add("kim")
    shown = a.post("lea", "shown #talk")

    assert [p.uri for p in hashtags.load([a.base], "talk", since)] == [shown]


def test_noindex_also_hides_copies_from_other_servers(fedi):
    a, b = fedi.add_server(["lea"]), fedi.add_server(["sam"])
    a.post("lea", "#talk")
    a.noindex.add("lea")

    assert hashtags.load([b.base, a.base], "talk", SINCE) == []


def test_skips_boosts_and_broken_entries(fedi, monkeypatch):
    a = fedi.add_server(["lea"])
    a.post("lea", "#talk")
    get_json = http.get_json

    def patched(url, **kwargs):
        data = get_json(url, **kwargs)
        if "/timelines/" in url:
            return [None, {}, {**data[0], "reblog": data[0]}, {**data[0], "created_at": "soon"}]
        return data

    monkeypatch.setattr(http, "get_json", patched)
    assert hashtags.load([a.base], "talk", SINCE) == []


def test_one_page_per_server_and_only_the_newest_are_kept(fedi, monkeypatch):
    a = fedi.add_server(["lea"])
    uris = [a.post("lea", "#talk") for _ in range(45)]

    assert [p.uri for p in hashtags.load([a.base], "talk", SINCE)] == uris[-40:]
    monkeypatch.setattr(hashtags, "MAX_POSTS", 30)
    assert [p.uri for p in hashtags.load([a.base], "talk", SINCE)] == uris[-30:]


def test_at_most_three_servers(fedi):
    servers = [fedi.add_server(["lea"]) for _ in range(4)]

    assert hashtags.load([s.base for s in servers], "talk", SINCE) == []
    assert not servers[3].requests


def test_failing_servers_are_skipped(fedi):
    a, b = fedi.add_server(["lea"]), fedi.add_server(["sam"])
    uri = a.post("lea", "#talk")
    b.tag_status = 422

    assert [p.uri for p in hashtags.load([b.base, "nonsense", a.base], "talk", SINCE)] == [uri]
    a.tag_status = 429
    with pytest.raises(FediError):
        hashtags.load([a.base, b.base], "talk", SINCE)
    with pytest.raises(FediError):
        hashtags.load([], "talk", SINCE)


def test_silent_server_does_not_block(fedi, monkeypatch):
    a = fedi.add_server(["lea"])
    uri = a.post("lea", "#talk")
    monkeypatch.setattr(hashtags, "TIMEOUT", 0.3)
    with socket.create_server(("127.0.0.1", 0)) as silent:  # accepts, never answers
        base = f"http://127.0.0.1:{silent.getsockname()[1]}"
        assert [p.uri for p in hashtags.load([base, a.base], "talk", SINCE)] == [uri]


def test_non_ascii_tag(fedi):
    a = fedi.add_server(["lea"])
    uri = a.post("lea", "#Bücher")

    assert [p.uri for p in hashtags.load([a.base], "bücher", SINCE)] == [uri]


@pytest.mark.parametrize("tag", ["", "#talk", "a b", "a/b", "../x", "a?b", "123", "1_2", "a" * 101, "talk\n"])
def test_invalid_tag(fedi, tag):
    a = fedi.add_server()
    with pytest.raises(FediError):
        hashtags.load([a.base], tag, SINCE)
    assert not a.requests


def test_posts_that_could_not_be_shown_or_hidden_are_left_out():
    with FakeFediverse() as fediverse:
        sam = fediverse.add_server(accounts=["sam"])
        late = sam.post("sam", "Far away #Licht")
        fediverse.posts[late].created_at = datetime(9999, 12, 31, 23, 59, tzinfo=UTC)
        sam.post("sam", "Now #Licht")
        found = hashtags.load([sam.base], "Licht", datetime(2000, 1, 1, tzinfo=UTC))
    assert [post.text for post in found] == ["Now #Licht"]
