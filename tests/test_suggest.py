"""Rules that read details from a file, with invented text."""

import time

import pytest

from apps.talks import suggest


def layout(*lines):
    """Lines as `pdftotext -bbox-layout` writes them: (top, height, text)."""
    return "".join(
        f'<line xMin="10" yMin="{top}" xMax="700" yMax="{top + height}">'
        + "".join(f'<word xMin="0" yMin="0" xMax="1" yMax="1">{word}</word>' for word in text.split())
        + "</line>"
        for top, height, text in lines
    )


def test_title_is_the_largest_type_in_reading_order():
    page = layout(
        (300, 20, "Lea Beispiel"), (150, 58, "Hackspace"), (90, 60, "Licht über dem"), (10, 12, "x")
    )
    assert suggest.title(page) == "Licht über dem Hackspace"


@pytest.mark.parametrize(
    "page",
    [
        "",
        layout((10, 80, "42"), (90, 90, "!!")),
        layout(*[(n * 30, 20, "Nur Fließtext") for n in range(5)]),
    ],
)
def test_no_title(page):
    assert suggest.title(page) == ""


def test_subtitle_is_the_leading_line_below_the_title():
    page = layout(
        (90, 60, "Licht"), (160, 58, "im Raum"), (240, 30, "Ein Jahr Basteln"), (300, 20, "Lea Beispiel")
    )
    assert suggest.title(page) == "Licht im Raum"
    assert suggest.subtitle(page) == "Ein Jahr Basteln"
    two = layout((90, 60, "Licht"), (240, 30, "Ein Jahr"), (280, 30, "&amp; mehr"), (330, 15, "Lea Beispiel"))
    assert suggest.subtitle(two) == "Ein Jahr & mehr"
    assert len(suggest.subtitle(layout((10, 60, "Licht"), (90, 30, "wort " * 100)))) <= 200


def test_subtitle_leaves_out_a_distant_second_line():
    for other in ("Lea Beispiel", "Chaos Camp, 25. März 2025"):
        page = layout((90, 60, "Licht"), (200, 30, "Ein Jahr Basteln"), (400, 30, other))
        assert suggest.subtitle(page) == "Ein Jahr Basteln"


def test_subtitle_of_a_hostile_file_is_quick():
    started = time.monotonic()
    suggest.subtitle(layout((10, 60, "Licht"), (90, 30, "a-" * 200_000)))
    assert time.monotonic() - started < 2


@pytest.mark.parametrize(
    "lines",
    [
        (),
        ((90, 60, "Licht"),),
        ((40, 30, "Reihe über dem Titel"), (90, 60, "Licht")),
        tuple((n * 30, 20, "Nur Fließtext") for n in range(5)),
        ((90, 60, "Licht"), *((200 + n * 30, 25, "Fließtext darunter") for n in range(3))),
        ((90, 60, "Licht"), (200, 25, "klein zuerst"), (240, 40, "Später größer")),
        ((90, 60, "Licht"), (500, 15, "Fußnote ganz unten")),
        ((90, 60, "Licht"), (200, 30, "Chaos Camp, 25. März 2025")),
        ((90, 60, "Licht"), (200, 30, "Treffen am 3.4.")),
        ((90, 60, "Licht"), (200, 30, "27. Dezember 2024 – 30. Dezember 2024")),
        ((90, 60, "Licht"), (200, 30, "Berlin, 14. März")),
        ((90, 60, "Licht"), (200, 30, "Berlin, 25/03/2025")),
        ((90, 60, "Licht"), (200, 30, "@lea@social.example")),
        ((90, 60, "Licht"), (200, 30, "www.beispiel.example")),
        ((90, 60, "Licht"), (200, 30, "beispiel.org/licht")),
    ],
)
def test_no_clear_subtitle(lines):
    assert suggest.subtitle(layout(*lines)) == ""


def test_title_is_plain_bounded_text_and_ignores_vertical_lines():
    assert suggest.title(layout((10, 40, "&lt;script&gt; &amp;"), (60, 39, "Hallo"))) == "<script> & Hallo"
    assert len(suggest.title(layout((10, 40, "wort " * 100)))) == 200
    vertical = '<line xMin="0" yMin="0" xMax="20" yMax="500"><word a="1">Wasserzeichen</word></line>'
    assert suggest.title(vertical + layout((10, 30, "Titel"))) == "Titel"


def test_language():
    assert suggest.language(["Wie wir das Licht in der Nacht sehen und nicht verlieren"]) == "de"
    assert suggest.language(["How we see the light of the night and what it is"]) == "en"
    assert suggest.language(["Licht Hackspace 2025"]) == ""
    assert suggest.language(["the and of der die das"]) == ""


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Kolloquium, 25. März 2025", "2025-03-25"),
        ("25.3.2025 · Berlin", "2025-03-25"),
        ("2025-03-25", "2025-03-25"),
        ("March 25th, 2025", "2025-03-25"),
        ("25 March 2025", "2025-03-25"),
        ("Berlin, Dez. 2024", "2024-12"),
        ("12.–14. März 2025", "2025-03"),
        ("38C3 – 27. Dezember 2024", "2024-12-27"),
        ("FOSDEM 2025 - 1 February 2025", "2025-02-01"),
        ("Saal 12 -\n27. Dezember 2024", "2024-12-27"),
        ("1. Aprİl 2025", ""),
        ("25. März 2025\nNewsletter März 2025", "2025-03-25"),
        ("1. März 2025 und 3. April 2025", ""),
        ("31. Februar 2025", ""),
        ("25. März 2099", ""),
        ("Stand 2025", ""),
        ("", ""),
    ],
)
def test_date(text, expected):
    assert suggest.date(text) == expected


def test_event_needs_whole_words_and_prefers_the_longest():
    known = ["Camp", "Chaos Camp", "OSC", "Kongress"]
    assert suggest.event("Vortrag beim CHAOS\ncamp", known) == "Chaos Camp"
    assert suggest.event("Bibliothekskongress und OSC", known) == ""
    assert suggest.event("", known) == ""


def test_subject_and_keywords():
    info = "Title:    x\nSubject:  Über Licht\nin zwei Zeilen\nKeywords: Licht; Nacht,  Himmel\nPages: 2\n"
    assert suggest.keywords(info) == ("Über Licht\nin zwei Zeilen", "Licht, Nacht, Himmel")
    assert suggest.keywords("Pages: 2\n") == ("", "")


def test_file_title():
    assert suggest.file_title("licht-im-hackspace.pdf") == "licht im hackspace"
