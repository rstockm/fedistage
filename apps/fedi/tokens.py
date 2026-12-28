"""Write tokens, one 0600 file each, outside of STATE_DIR and backups."""

import json
import os
import re
import secrets
import time
from pathlib import Path

from django.conf import settings

from . import oauth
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


def _read(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text())
        data["token"], data["scopes"]
        return data
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _expired(path: Path) -> bool:
    return time.time() >= path.stat().st_mtime + settings.ACTION_TOKEN_SECONDS


def _discard(path: Path, keep: str | None = None) -> None:
    data = _read(path)
    path.unlink(missing_ok=True)
    if data and data.get("base") and data["token"] != keep:
        oauth.revoke(data["base"], data["token"])


def _purge(directory: Path) -> None:
    for path in directory.iterdir():
        try:
            if _KEY.fullmatch(path.name) and _expired(path):
                _discard(path)
        except OSError:
            pass


def store(token: str, scopes, base: str) -> str:
    directory = _directory()
    _purge(directory)
    key = secrets.token_urlsafe(32)
    fd = os.open(directory / key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as handle:
        json.dump({"token": token, "scopes": list(scopes), "base": base}, handle)
    return key


def load(key) -> tuple[str, list[str]] | None:
    """Read a token. Every use restarts its lifetime (the file time)."""
    if not isinstance(key, str) or not _KEY.fullmatch(key):
        return None
    path = _directory() / key
    try:
        if _expired(path):
            _discard(path)
            return None
        data = _read(path)
        if data is None:
            return None
        os.utime(path)
    except OSError:
        return None
    return data["token"], data["scopes"]


def revoke(key, keep: str | None = None) -> None:
    """Delete locally and revoke at the home server, unless it is the token to keep."""
    if isinstance(key, str) and _KEY.fullmatch(key):
        _discard(_directory() / key, keep)


def delete(key) -> None:
    """Delete locally only, for tokens the home server already rejects."""
    if isinstance(key, str) and _KEY.fullmatch(key):
        (_directory() / key).unlink(missing_ok=True)
