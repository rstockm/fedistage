"""Tab icon, home screen icons and web app manifest."""

import json
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def test_pages_link_icons(client, db):
    page = client.get("/").content.decode()
    for name in ("favicon.ico", "favicon.svg", "apple-touch-icon", "manifest", "mark.svg"):
        assert name in page


def test_manifest_icons_exist_in_the_declared_size():
    manifest = json.loads((STATIC / "manifest.webmanifest").read_text())
    for icon in manifest["icons"]:
        header = (STATIC / icon["src"]).read_bytes()[:24]
        size = f"{int.from_bytes(header[16:20])}x{int.from_bytes(header[20:24])}"
        assert size == icon["sizes"]
