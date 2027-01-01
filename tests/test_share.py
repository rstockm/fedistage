"""Sharing a slide: the panel at the stage, the card and the QR code."""

import pytest

from .test_pages import announce, html, owner, talk  # noqa: F401

pytestmark = pytest.mark.django_db


def test_card_and_panel_show_the_code(client, talk):  # noqa: F811
    base = f"/p/{talk.pk}/v/1/s/2/"
    page = html(client.get(base))
    assert page.count("data-share>") == 2  # card and panel
    assert 'id="permalink"' in page and 'id="permalink-panel"' in page
    assert f'src="{base}qr.svg"' in page and f'href="{base}qr.png"' in page


def test_code_formats(client, talk):  # noqa: F811
    base = f"/p/{talk.pk}/v/1/s/2/"
    vector = client.get(f"{base}qr.svg")
    assert vector["Content-Type"] == "image/svg+xml"
    assert b"viewBox" in vector.content and b"#fff" in vector.content
    picture = client.get(f"{base}qr.png")
    assert picture["Content-Type"] == "image/png" and picture.content.startswith(b"\x89PNG")


def test_code_follows_the_slide_rules(client, talk):  # noqa: F811
    assert client.get(f"/p/{talk.pk}/v/1/s/9/qr.svg").status_code == 404
    talk.withdrawn_at = talk.current.published_at
    talk.save()
    assert client.get(f"/p/{talk.pk}/v/1/s/2/qr.png").status_code == 410


def test_posting_a_slide_asks_first(client, talk):  # noqa: F811
    base = f"/p/{talk.pk}/v/1/s/2/"
    announce(talk)
    client.force_login(talk.owner)
    session = client.session
    session["identity"] = {"acct": "lea@social.example", "base": "https://social.example"}
    session.save()
    page = html(client.get(base))
    assert page.count(f'href="{base}als-bild/"') == 1  # in the card, not in the panel
    preview = html(client.get(f"{base}als-bild/"))
    assert "@lea@social.example" in preview and "Jetzt posten" in preview
    assert f"{base}image.png" in preview
    assert not talk.current.slides.get(position=2).posts.exists()


def test_only_the_speaker_sees_the_preview(client, talk):  # noqa: F811
    announce(talk)
    base = f"/p/{talk.pk}/v/1/s/2/"
    assert client.get(f"{base}als-bild/")["Location"] == base
