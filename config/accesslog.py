"""Access log of gunicorn without personal links: whoever knows such an address may use it (ADR-0021)."""

import re

from gunicorn.glogging import Logger


def masked(path: str) -> str:
    return re.sub(r"(/mitvortragend/)[^/]+", r"\1-", path)


class AccessLogger(Logger):
    def atoms(self, *args, **kwargs):
        atoms = super().atoms(*args, **kwargs)
        return atoms | {"U": masked(atoms["U"] or "")}
