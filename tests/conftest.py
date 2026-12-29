import pytest


@pytest.fixture(autouse=True)
def state_dir(settings, tmp_path):
    """Every test has its own files in the local store."""
    settings.STATE_DIR = tmp_path / "state"
    settings.FILES_DIR = settings.STATE_DIR / "files"
    settings.FILES_DIR.mkdir(parents=True)
    local = settings.STORAGES["local"]
    options = local["OPTIONS"] | {"location": settings.FILES_DIR}
    settings.STORAGES = settings.STORAGES | {"local": local | {"OPTIONS": options}}
