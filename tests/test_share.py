"""Sharing a slide: the panel at the stage, the card and the QR code."""

import pytest

from .test_pages import html, owner, talk  # noqa: F401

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
