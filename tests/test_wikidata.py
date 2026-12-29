"""The Wikidata lookup, without network: http.get_json is replaced."""

from urllib.parse import parse_qs, urlsplit

import pytest

from apps.fedi import http
from apps.fedi.errors import FediError
from apps.talks import wikidata


def statement(value, rank="normal", snaktype="value"):
    return {"rank": rank, "mainsnak": {"snaktype": snaktype, "datavalue": {"value": value}}}


def time(text, precision):
    return {"time": text, "precision": precision}


def entity(qid, name="Event", claims=None, **extra):
    return {"id": qid, "labels": {"en": {"value": name}}, "claims": claims or {}, **extra}


@pytest.fixture
def api(monkeypatch):
    """Answer requests from `entities` and `hits`; remember what was asked."""

    class Api:
        entities, hits, calls, answer = {}, [], [], None

        def __call__(self, url, **kwargs):
            params = {key: value[0] for key, value in parse_qs(urlsplit(url).query).items()}
            self.calls.append((params, kwargs))
            if self.answer is not None:
                return self.answer
            if params["action"] == "query":
                pages = {str(i): {"title": qid, "index": i} for i, qid in enumerate(self.hits, 1)}
                return {"query": {"pages": dict(reversed(pages.items()))}}
            ids = params["ids"].split("|")
            return {"entities": {qid: self.entities.get(qid, {"id": qid, "missing": ""}) for qid in ids}}

    fake = Api()
    fake.entities, fake.hits, fake.calls = {}, [], []
    monkeypatch.setattr(http, "get_json", fake)
    return fake


def test_search_reads_claims_and_place_labels_in_search_order(api):
    api.hits = ["Q2", "Q3", "Q1"]
    claims = {
        "P580": [statement(time("+2024-12-27T00:00:00Z", 11))],
        "P582": [statement(time("+2024-12-30T00:00:00Z", 11))],
        "P585": [statement(time("+1999-00-00T00:00:00Z", 9))],
        "P276": [statement({"id": "Q64"})],
        "P856": [statement("https://events.ccc.de/congress/2024/")],
        "P2572": [statement("#38c3")],
    }
    api.entities = {
        "Q1": entity("Q1", "Last"),
        "Q2": entity("Q2", "38C3", claims, descriptions={"de": {"value": "Kongress"}}),
        "Q3": {"id": "Q3", "labels": {}},
        "Q64": {"id": "Q64", "labels": {"de": {"value": "Hamburg"}}},
    }
    first, last = wikidata.search("38C3")
    assert first == wikidata.Candidate(
        "Q2",
        "38C3",
        "Kongress",
        "2024-12-27",
        "2024-12-30",
        "Hamburg",
        "https://events.ccc.de/congress/2024/",
        "38c3",
    )
    assert last == wikidata.Candidate("Q1", "Last", "", "", "", "", "", "")
    assert [params["action"] for params, _ in api.calls] == ["query", "wbgetentities", "wbgetentities"]
    assert api.calls[0][0]["gsrsearch"] == "38C3"
    assert api.calls[0][0]["gsrlimit"] == "6"


def test_user_agent_names_our_origin_and_time_is_bounded(api, settings):
    settings.PUBLIC_ORIGIN = "https://stage.example"
    wikidata.search("x")
    _, kwargs = api.calls[0]
    assert kwargs["headers"] == {"User-Agent": "FediStage (https://stage.example)"}
    assert kwargs["timeout"] == 6


def test_empty_query_and_invalid_id_send_no_request(api):
    assert wikidata.search("  \n ") == []
    for qid in ["", "Q0", "Q01", "q1", "Q1|Q2", "Q1\n", "Q١", "Q1234567890123", None, 5]:
        assert wikidata.get(qid) is None
    assert api.calls == []


def test_long_query_is_cut(api):
    wikidata.search("😀" * 1000)
    assert len(api.calls[0][0]["gsrsearch"]) == 150


@pytest.mark.parametrize(
    "value, expected",
    [
        (time("+2025-00-00T00:00:00Z", 9), "2025"),
        (time("+2025-03-00T00:00:00Z", 10), "2025-03"),
        (time("+2025-03-25T00:00:00Z", 11), "2025-03-25"),
        (time("+2025-00-00T00:00:00Z", 8), ""),
        (time("+2025-02-30T00:00:00Z", 11), ""),
        (time("+2025-00-00T00:00:00Z", 10), ""),
        (time("+0000-00-00T00:00:00Z", 9), ""),
        (time("-2025-01-01T00:00:00Z", 11), ""),
        (time("+12025-01-01T00:00:00Z", 11), ""),
        (time("+2025-01-01T00:00:00Z", "11"), ""),
        (time(None, 11), ""),
        ("2025", ""),
    ],
)
def test_precision(api, value, expected):
    api.entities = {"Q1": entity("Q1", claims={"P585": [statement(value)]})}
    assert wikidata.get("Q1").start == expected


def test_statement_rank(api):
    claims = {
        "P2572": [statement("old", "deprecated"), statement("normal"), statement("best", "preferred")],
        "P856": [
            statement("https://old.example/", "deprecated"),
            statement(None, snaktype="somevalue"),
            statement("http://insecure.example/"),
            statement("https://ok.example/"),
        ],
    }
    api.entities = {"Q1": entity("Q1", claims=claims)}
    found = wikidata.get("Q1")
    assert (found.hashtag, found.website) == ("best", "https://ok.example/")


@pytest.mark.parametrize(
    "url",
    [
        "http://a.example/",
        "javascript:alert(1)",
        "https://u:p@a.example/",
        "https://a.example/a b",
        "https://a.example/\ud800",
        "https://a.example/" + "a" * 500,
        "https://[x",
        7,
    ],
)
def test_unsafe_website(api, url):
    api.entities = {"Q1": entity("Q1", claims={"P856": [statement(url)]})}
    assert wikidata.get("Q1").website == ""


@pytest.mark.parametrize("tag", ["", "#", "2025", "20_25", "a b", "a-b", "##a", "a" * 101, "a\n", None])
def test_unusable_hashtag(api, tag):
    api.entities = {"Q1": entity("Q1", claims={"P2572": [statement(tag)]})}
    assert wikidata.get("Q1").hashtag == ""


@pytest.mark.parametrize(
    "labels, expected",
    [
        ({"fr": {"value": "fr"}, "en": {"value": "en"}, "de": {"value": "de"}}, "fr"),
        ({"mul": {"value": "mul"}, "de": {"value": "de"}, "en": {"value": "en"}}, "de"),
        ({"mul": {"value": "mul"}, "en": {"value": "en"}}, "en"),
        ({"ja": {"value": "ja"}, "mul": {"value": "mul"}}, "mul"),
        ({"ja": {"value": "ja"}}, "ja"),
    ],
)
def test_label_fallback(api, labels, expected):
    api.entities = {"Q1": {"id": "Q1", "labels": labels}}
    assert wikidata.get("Q1", language="fr").name == expected


def test_texts_are_bounded_and_cleaned(api):
    api.entities = {
        "Q1": entity("Q1", "a\x00b\ud800\n" + "n" * 999, {"P276": [statement({"id": "Q2"})]},
                     descriptions={"de": {"value": "d" * 999}}),
        "Q2": entity("Q2", "p" * 999),
    }  # fmt: skip
    found = wikidata.get("Q1")
    assert found.name.startswith("ab n")
    assert (len(found.name), len(found.description), len(found.place)) == (200, 300, 200)


def test_unknown_and_merged_items(api):
    assert wikidata.get("Q5") is None
    api.answer = {"error": {"code": "no-such-entity"}}
    assert wikidata.get("Q999999999999") is None
    api.answer = {"entities": {"Q7": entity("Q7")}}
    assert wikidata.get("Q6").id == "Q7"


JUNK = [None, True, 0, "x", [], [1], {}, {"a": []}, [{"id": "Q1"}]]


@pytest.mark.parametrize("junk", JUNK)
def test_hostile_data_raises_nothing_but_fedi_error(api, junk):
    shapes = [
        junk,
        {"query": junk},
        {"query": {"pages": junk}},
        {"query": {"pages": {"1": junk, "2": {"title": junk, "index": junk}}}},
        {"error": junk},
        {"entities": junk},
        {"entities": {"Q1": junk}},
        {"entities": {"Q1": {"id": junk}}},
        {"entities": {"Q1": {"id": "Q1", "labels": junk, "descriptions": junk, "claims": junk}}},
        {"entities": {"Q1": entity("Q1", claims=junk)}},
        {
            "entities": {
                "Q1": entity("Q1", claims={"P580": junk, "P276": [junk], "P856": [{"mainsnak": junk}]})
            }
        },
        {"entities": {"Q1": entity("Q1", claims={p: [statement(junk)] for p in ("P580", "P276", "P2572")})}},
    ]
    for shape in shapes:
        api.answer = shape
        for call in (lambda: wikidata.search("x"), lambda: wikidata.get("Q1")):
            try:
                call()
            except FediError:
                pass


def test_api_error_is_a_fedi_error(api):
    api.answer = {"error": {"code": "ratelimited"}}
    with pytest.raises(FediError):
        wikidata.search("x")
