"""Markdown of descriptions and slide texts: rendered safely, restored carefully."""

import time

import pytest
from django.contrib.auth import get_user_model

from apps.talks.markdown import render
from apps.talks.models import Slide, Talk, Version
from apps.talks.slidetext import to_markdown

LINK = '<a href="{0}" rel="noopener noreferrer">{1}</a>'


@pytest.mark.parametrize(
    ("text", "html"),
    [
        ("eins\nzwei\n\ndrei", "<p>eins<br>\nzwei</p>\n<p>drei</p>"),
        ("# Titel\n### Klein ##", "<h3>Titel</h3>\n<h5>Klein</h5>"),
        ("#40C3 und C#", "<p>#40C3 und C#</p>"),
        ("**fett** *kursiv* __f__ _k_ ~~weg~~", "<p><strong>fett</strong> <em>kursiv</em> <strong>f</strong>"
         " <em>k</em> <del>weg</del></p>"),
        ("***beides*** `a*b*c`", "<p><strong><em>beides</em></strong> <code>a*b*c</code></p>"),
        ("Nutzer*innen und Leser*innen, snake_case_name, 2 * 3 * 4",
         "<p>Nutzer*innen und Leser*innen, snake_case_name, 2 * 3 * 4</p>"),
        (r"\*nicht\* \# so", "<p>*nicht* # so</p>"),
        ("Themen:\n- a\n- b\n  - c\n\nEnde",
         "<p>Themen:</p>\n<ul><li>a</li>\n<li>b\n<ul><li>c</li></ul></li></ul>\n<p>Ende</p>"),
        ("3. drei\n4. vier", '<ol start="3"><li>drei</li>\n<li>vier</li></ol>'),
        ("1. Juni 2022\n2. Mai", "<p>1. Juni 2022<br>\n2. Mai</p>"),
        ("24. 12. 2022 in Berlin", "<p>24. 12. 2022 in Berlin</p>"),
        ("Das war im Jahr\n1998. Danach", "<p>Das war im Jahr<br>\n1998. Danach</p>"),
        ("> Zitat\n> weiter\n\n---", "<blockquote><p>Zitat<br>\nweiter</p></blockquote>\n<hr>"),
        ("```\n<b> *x*\n```", "<pre><code>&lt;b&gt; *x*</code></pre>"),
        ("", ""),
    ],
)  # fmt: skip
def test_render(text, html):
    assert render(text) == html


@pytest.mark.parametrize(
    ("text", "html"),
    [
        ("[Seite](https://a.example/x_(y))", LINK.format("https://a.example/x_(y)", "Seite")),
        ("[*Seite*](www.a.example)", LINK.format("https://www.a.example", "<em>Seite</em>")),
        ("https://a.example/a_b_c.", LINK.format("https://a.example/a_b_c", "https://a.example/a_b_c") + "."),
        ("<https://a.example/>", LINK.format("https://a.example/", "https://a.example/")),
        ("[https://a.example](https://b.example)", LINK.format("https://b.example", "https://a.example")),
        # A picture is never loaded from elsewhere.
        ("![Bild](https://a.example/b.png)", LINK.format("https://a.example/b.png", "Bild")),
    ],
)
def test_links(text, html):
    assert render(text) == f"<p>{html}</p>"


@pytest.mark.parametrize(
    "text",
    [
        "<script>alert(1)</script>",
        "[x](javascript:alert(1))",
        "[x](data:text/html,<script>)",
        '[x](https://a.example/"onclick="alert(1))',
        'https://a.example/"onmouseover="alert(1)',
        "[<img src=x onerror=alert(1)>](https://a.example)",
        "`<img src=x>`",
        "# <svg onload=alert(1)>",
        "```<script>\n</code><script>\n```",
    ],
)
def test_no_foreign_html(text):
    html = render(text)
    for bad in ("<script", "<img", "<svg", 'href="javascript', 'href="data', '"onclick', '"onmouse'):
        assert bad not in html
    assert render(to_markdown(text)).count("<script") == 0


@pytest.mark.parametrize(
    "text",
    ["**a " * 1250, "*a" * 2500, "`" * 5000, "` " * 2500, "[" * 5000, "[a](" * 1250, "> " * 2500, "- " * 2500,
     "_a " * 1600, "~~a" * 1600, "\\" * 5000, "1. " * 1600, "a\n\n" * 1600, "www." * 1250, "# " + " #" * 2400,
     "[a](https://a.b/" + "(a" * 2400, "***a " * 1000],
)  # fmt: skip
def test_hostile_input_stays_fast(text):
    start = time.monotonic()
    render(text)
    render(to_markdown(text * 20))  # slide texts may be longer
    assert time.monotonic() - start < 3


@pytest.mark.parametrize(
    ("text", "markdown"),
    [
        # Numbers, wrapped lines and an address; the sentence below is not part of the list.
        ("Mach mit beim Plan.\n1. Plan lesen und gut finden\n2. Ins eigene Netzwerk und in den Verein\n"
         "tragen: erzähl es weiter\n3. Ankommen:\na.example/c/40\n\nBis bald.",
         "# Mach mit beim Plan.\n\n1.  Plan lesen und gut finden\n"
         "2.  Ins eigene Netzwerk und in den Verein tragen: erzähl es weiter\n"
         "3.  Ankommen:\n    a.example/c/40\n\nBis bald."),
        # A complete last item is followed by text without a blank line.
        ("Unser Ziel\n\n• einen einfachen Einstieg für alle im Haus\n• ein Werkzeug.\nNur gemeinsam",
         "# Unser Ziel\n\n- einen einfachen Einstieg für alle im Haus\n- ein Werkzeug.\n\nNur gemeinsam"),
        # Symbol fonts: two levels, the inner bullets on lines of their own.
        ("Varianten von Karten und\nKurven\n\n\uf0dc Erste\n\uf0e0\n\nFür: Lea\n\n"
         "\uf0dc Zweite\n\uf0e0\n\nFür: Sam",
         "# Varianten von Karten und Kurven\n\n- Erste\n  - Für: Lea\n- Zweite\n  - Für: Sam"),
        # Bullets set apart are the outer level.
        ("Bilanz nach einem Jahr\n\n•\n\nKein Ausfall\n\n•\n\nAufrufe:\n• 653\n• 111\n\n•\n\nEnde",
         "# Bilanz nach einem Jahr\n\n- Kein Ausfall\n- Aufrufe:\n  - 653\n  - 111\n- Ende"),
        # All bullets or numbers first, then all texts.
        ("Karten und Daten\n•\n•\n\nSechzig Hefte\nAlle Jahre",
         "# Karten und Daten\n\n- Sechzig Hefte\n- Alle Jahre"),
        ("Der Ablauf\n1.\n2.\n\nAuswahl\nDruck", "# Der Ablauf\n\n1.  Auswahl\n2.  Druck"),
        # Not assignable: keep the text, invent nothing.
        ("•\n•\n•\n\nEins\nZwei", "Eins\nZwei"),
        # Numbers that do not count anything.
        ("2. Schritt\nSpeicher\n• Platte\n• Band", "# 2\\. Schritt\n\nSpeicher\n\n- Platte\n- Band"),
        ("Debatten\n\n1. Juni 2022 · Seite 12", "# Debatten\n\n1\\. Juni 2022 · Seite 12"),
        ("§ 5 Urheberrecht\n§ 6 Werke", "# § 5 Urheberrecht\n\n§ 6 Werke"),
        # Labels stay apart, sentences flow.
        ("Projekte managen\nDokumente erstellen", "# Projekte managen\n\nDokumente erstellen"),
        ("Daten\n\nKarten", "Daten\n\nKarten"),
        ("Die Bibliothek\nals virtueller Raum", "Die Bibliothek als virtueller Raum"),
        ("menschen, nicht stuﬀ", "menschen, nicht stuff"),
        # Slides are not written in Markdown.
        ("a * b * c und *so* [x](y) `z` <b>", "a \\* b \\* c und \\*so\\* \\[x](y) \\`z\\` \\<b>"),
        ("Titel in C #\nText hier", "# Titel in C \\#\n\nText hier"),
        ("Zwei\n1.", "Zwei\n1\\."),
        ("o gato preto\no rato azul", "o gato preto o rato azul"),
        ("", ""),
        ("•", ""),
    ],
)  # fmt: skip
def test_slide_text(text, markdown):
    assert to_markdown(text) == markdown


@pytest.mark.parametrize(
    "text",
    [
        "".join(f"{chr(0xE000 + i)} a\n" for i in range(6400)),
        "https://a.example/" + ")" * 100_000,
        "https://a.example/-\n" + "x-\n" * 33_000,
    ],
)
def test_hostile_slide_stays_small_and_fast(text):
    start = time.monotonic()
    assert len(render(to_markdown(text))) < 10 * len(text)
    assert time.monotonic() - start < 3


def test_address_before_an_angle_bracket():
    assert render(to_markdown("Siehe https://a.example/x<b>")) == (
        "<p>Siehe " + LINK.format("https://a.example/x", "https://a.example/x") + "&lt;b&gt;</p>"
    )


def test_slide_text_shows_what_was_written():
    html = render(to_markdown("Zeichen auf Folien\n\n# 1 > 0\n\n**laut** mit_unter_strich\n\n+\n\n---"))
    assert html == (
        "<h3>Zeichen auf Folien</h3>\n<p># 1 &gt; 0</p>\n<p>**laut** mit_unter_strich</p>\n<p>+</p>\n"
        "<p>---</p>"
    )


@pytest.mark.django_db
def test_player_formats_slide_and_description(client):
    lea = get_user_model().objects.create(username="lea@chaos.example")
    talk = Talk.objects.create(owner=lea, description="Mit **Karten**.\n<b>roh</b>")
    version = Version.objects.create(
        talk=talk, number=1, state=Version.State.PUBLISHED, title="Karten", source_name="a.pdf"
    )
    Slide.objects.create(version=version, position=1, text="Zwei Dinge\n• Karte\n• Kurve")
    talk.current = version
    talk.save()
    page = client.get(f"/p/{talk.pk}/v/1/s/1/").content.decode()
    assert "<h2>Text der Folie</h2>" in page
    assert "<h3>Zwei Dinge</h3>\n<ul><li>Karte</li>\n<li>Kurve</li></ul>" in page
    assert "<p>Mit <strong>Karten</strong>.<br>\n&lt;b&gt;roh&lt;/b&gt;</p>" in page
