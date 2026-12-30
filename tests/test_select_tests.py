"""Which tests CI runs for a pull request: .github/select-tests.sh."""

import subprocess

import pytest
from django.conf import settings


def select(*paths):
    script = settings.BASE_DIR / ".github" / "select-tests.sh"
    changed = "".join(f"{path}\n" for path in paths)
    return subprocess.run(["sh", script], input=changed, capture_output=True, text=True, check=True).stdout


def test_changes_away_from_the_import_skip_the_conversions():
    changed = [
        "CloudronManifest.json",
        "README.md",
        "static/app.css",
        "templates/talks/player.html",
        "apps/talks/views_public.py",
        "tests/test_pages.py",
    ]
    assert select(*changed) == "subset\n"


@pytest.mark.parametrize(
    "path",
    [
        "apps/talks/importer.py",
        "apps/talks/sandbox.py",
        "apps/talks/jail.py",
        "apps/talks/keynote.py",
        "apps/talks/vectors.py",
        "apps/talks/storage.py",
        "apps/talks/publishing.py",
        "apps/talks/models.py",
        "apps/talks/migrations/0001_initial.py",
        "apps/talks/management/commands/run_imports.py",
        "apps/talks/something_new.py",
        "config/settings.py",
        "demo/make_demo.py",
        "tests/test_import.py",
        "tests/test_keynote.py",
        "tests/data/fixture.key",
        "tests/conftest.py",
        "pyproject.toml",
        "uv.lock",
        "Makefile",
        "Dockerfile",
        ".github/workflows/ci.yml",
        ".github/select-tests.sh",
        '"docs/quoted by git.md"',
    ],
)
def test_anything_else_runs_everything(path):
    assert select("README.md", path, "static/app.css") == "all\n"


def test_an_unknown_change_set_runs_everything():
    assert select() == "all\n"


def test_files_with_conversion_tests_run_everything():
    """Otherwise a pull request changing such a test would skip it."""
    marker = "mark." + "conversion"  # split, so that this file does not count itself
    for path in settings.BASE_DIR.glob("tests/test_*.py"):
        if marker in path.read_text():
            assert select(f"tests/{path.name}") == "all\n", f"list {path.name} in .github/select-tests.sh"
