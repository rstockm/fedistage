"""Links are read from the reading texts, per slide and for the whole presentation."""

import pytest
from django.contrib.auth import get_user_model

from apps.talks import links, publishing
from apps.talks.models import Slide, Talk, Version


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Siehe https://a.example/x, und (www.b.example).", ["https://a.example/x", "www.b.example"]),
        ("github.com/lea/repo\nbeispiel.de/über", ["github.com/lea/repo", "beispiel.de/über"]),
        ("https://de.wikipedia.org/wiki/A_(B)", ["https://de.wikipedia.org/wiki/A_(B)"]),
        ("lea@social.example @lea@chaos.social/x Node.js und/oder https://", []),
        ("https://a.example/sehr-\nlang/pfad", ["https://a.example/sehr-lang/pfad"]),
        ("https://a.example/pfad/\nteil-zwei.html", ["https://a.example/pfad/teil-zwei.html"]),
        ("https://a.example/pfad\n?id=7", ["https://a.example/pfad?id=7"]),
        ("https://a.example/\nDanke für alles.", ["https://a.example/"]),
        ("https://a.example/\nhttps://b.example", ["https://a.example/", "https://b.example"]),
        ("https://a.example/\n2024", ["https://a.example/"]),
        ("https://a.example/\nz.B. so", ["https://a.example/"]),
        ("https://a.example/x\n& mehr", ["https://a.example/x"]),
        ("https://a.example/x\n/ Foto: Lea", ["https://a.example/x"]),
    ],
)
def test_find(text, found):
    assert links.find(text) == found


def test_label_breaks_at_slashes_and_is_escaped():
    [(href, label, _)] = links.items(["www.a.example/x/y?q=<"])
    assert href == "https://www.a.example/x/y?q="
    assert label == "<b>www.a.example</b>/<wbr>x/<wbr>y<wbr>?q="


@pytest.mark.parametrize(
    ("text", "icon"),
    [
        ("youtu.be/x", "youtube"),
        ("https://www.YouTube.com/watch?v=1", "youtube"),
        ("rstockm.github.io/mastowall/", "github"),
        ("https://de.wikipedia.org", "wikipedia"),
        ("https://social.bund.de/@x", "mastodon"),
        ("https://openbiblio.social", "mastodon"),
        ("https://x.com:443/a", "x"),
        ("https://notyoutube.com", "web"),
        ("https://youtube.com.example", "web"),
    ],
)
def test_icon(text, icon):
    assert links.items([text])[0][2] == icon


def test_every_icon_is_in_the_sprite(settings):
    sprite = (settings.BASE_DIR / "static/icons/links.svg").read_text()
    for name in ["web", *(name for name, _ in links.ICONS)]:
        assert f'<symbol id="{name}"' in sprite


@pytest.mark.django_db
def test_player_lists_links_of_slide_and_presentation(client):
    owner = get_user_model().objects.create(username="lea@social.example")
    talk = Talk.objects.create(owner=owner)
    version = Version.objects.create(talk=talk, title="T", source_name="a.pdf", state=Version.State.READY)
    texts = ["https://one.example", "ohne", "https://one.example https://two.example"]
    for position, text in enumerate(texts, 1):
        Slide.objects.create(version=version, position=position, text=text)
    publishing.publish(version)

    def shown(position):
        context = client.get(f"/p/{talk.pk}/v/1/s/{position}/").context
        return [link[0] for link in context["slide_links"]], [link[0] for link in context["talk_links"]]

    every = ["https://one.example", "https://one.example", "https://two.example"]
    assert shown(1) == (["https://one.example"], every)
    assert shown(2) == ([], every)
