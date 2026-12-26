"""Short-lived write tokens, one 0600 file each, outside of STATE_DIR and backups."""

import json
import os
import re
import secrets
import time
from pathlib import Path

from django.conf import settings

from .errors import FediError

_KEY = re.compile(r"[A-Za-z0-9_-]{43}")


def _directory() -> Path:
    directory = Path(settings.ACTION_TOKEN_DIR)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    # The default lives in /tmp: refuse a directory prepared by somebody else.
    info = directory.lstat()
    if directory.is_symlink() or info.st_uid != os.getuid():
        raise FediError("Token directory is not owned by this service.")
    if info.st_mode & 0o077:
        directory.chmod(0o700)
    return directory


def _purge(directory: Path) -> None:
    limit = time.time() - settings.ACTION_TOKEN_SECONDS
    for path in directory.iterdir():
        try:
            if _KEY.fullmatch(path.name) and path.stat().st_mtime < limit:
                path.unlink()
        except OSError:
            pass


def store(token: str, scopes) -> str:
    directory = _directory()
    _purge(directory)
    key = secrets.token_urlsafe(32)
    fd = os.open(directory / key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as handle:
        json.dump({"token": token, "scopes": list(scopes), "created": time.time()}, handle)
    return key


def load(key) -> tuple[str, list[str]] | None:
    if not isinstance(key, str) or not _KEY.fullmatch(key):
        return None
    try:
        data = json.loads((_directory() / key).read_text())
        if time.time() >= data["created"] + settings.ACTION_TOKEN_SECONDS:
            delete(key)
            return None
        return data["token"], data["scopes"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def delete(key) -> None:
    if isinstance(key, str) and _KEY.fullmatch(key):
        (_directory() / key).unlink(missing_ok=True)
