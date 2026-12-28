"""Publishing keeps the public slide search in sync with the current version."""

import pytest
from django.contrib.auth import get_user_model

from apps.talks import publishing, search
from apps.talks.models import Slide, Talk, Version


@pytest.fixture
def talk(db):
    user_model = get_user_model()
    owner = user_model.objects.create_user(**{user_model.USERNAME_FIELD: "owner"})
    return Talk.objects.create(owner=owner)


@pytest.fixture
def make_version(talk):
    def factory(texts, state=Version.State.READY):
        version = Version.objects.create(
            talk=talk, title="Testvortrag", source_name="slides.pdf", state=state
        )
        for position, text in enumerate(texts, start=1):
            Slide.objects.create(version=version, position=position, text=text)
        return version

    return factory


@pytest.mark.django_db
def test_publish_sets_number_current_and_indexes_slides(talk, make_version):
    version = make_version(["Eisbär", "Polarlicht", "Nordlicht"])
    slide = version.slides.get(position=2)

    publishing.publish(version)

    version.refresh_from_db()
    talk.refresh_from_db()
    assert version.number == 1
    assert version.state == Version.State.PUBLISHED
    assert talk.current_id == version.pk
    assert search.search("Polarlicht") == [slide.pk]


@pytest.mark.django_db
def test_prefix_search_finds_slide(talk, make_version):
    version = make_version(["Eisbär", "Polarlicht", "Nordlicht"])
    slide = version.slides.get(position=2)

    publishing.publish(version)

    assert search.search("Polar") == [slide.pk]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("query", "positions"),
    [
        ("licht", {2, 3}),  # end of a word, and inside "Nordlichter"
        ("olarlich", {2}),
        ("BÄR", {1}),
        ("bar", {1}),
        ("ki", {4, 5}),  # two letters: whole word and end of a word
        ("licht leucht", {2}),  # all words must match
        ("licht eis", set()),
        ("AND", set()),  # operators are plain words
    ],
)
def test_finds_parts_of_words(talk, make_version, query, positions):
    texts = ["Eisbär", "Polarlicht leuchtet", "Nordlichter", "KI im Alltag", "GenKI"]
    version = make_version(texts)
    publishing.publish(version)

    hits = search.search(query)

    assert {version.slides.get(pk=pk).position for pk in hits} == positions


@pytest.mark.django_db
def test_many_matching_words_keep_word_beginnings(talk, make_version, monkeypatch):
    monkeypatch.setattr(search, "MAX_TERMS", 1)
    version = make_version(["Lichtung", "Polarlicht", "Nordlicht"])
    publishing.publish(version)

    hits = search.search("licht")

    assert version.slides.get(position=1).pk in hits
    assert len(hits) == 2


@pytest.mark.django_db
def test_new_version_replaces_index(talk, make_version):
    first = make_version(["Eisbär", "Polarlicht", "Nordlicht"])
    publishing.publish(first)

    second = make_version(["Eisbär", "Nordlicht", "Polarlicht"])
    publishing.publish(second)

    assert search.search("Polarlicht") == [second.slides.get(position=3).pk]


@pytest.mark.django_db
def test_withdraw_removes_hits(talk, make_version):
    version = make_version(["Eisbär", "Polarlicht", "Nordlicht"])
    publishing.publish(version)
    assert search.search("Polarlicht")

    publishing.withdraw(talk)

    assert search.search("Polarlicht") == []
    assert search.search("licht") == []


@pytest.mark.django_db
@pytest.mark.parametrize("query", ["", "   ", "!!! ???", "---"])
def test_empty_or_symbol_only_query_returns_empty(query):
    assert search.search(query) == []


@pytest.mark.django_db
def test_publish_rejects_queued_version(make_version):
    version = make_version(["Eisbär", "Polarlicht"], state=Version.State.QUEUED)

    with pytest.raises(publishing.NotPublishable):
        publishing.publish(version)
