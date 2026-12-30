"""Every date field uses the date picker (docs/styleguide.md)."""

import re
from pathlib import Path

TEMPLATES = Path(__file__).parent.parent / "templates"


def test_no_native_date_fields():
    native = re.compile(r"""type=["']?(date|datetime-local|month|week)\b""")
    assert not [path.name for path in TEMPLATES.rglob("*.html") if native.search(path.read_text())]


def test_pages_with_date_fields_load_the_picker():
    pages = [p for p in TEMPLATES.rglob("*.html") if re.search(r"<input[^>]*\sdata-date[\s>]", p.read_text())]
    assert pages
    assert not [p.name for p in pages if "talks/_pickers.html" not in p.read_text()]
