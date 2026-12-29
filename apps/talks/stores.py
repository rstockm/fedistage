"""Local store for presentation files."""

import os
import shutil
import tempfile
from pathlib import Path

from django.core.files.storage import FileSystemStorage


class LocalStore(FileSystemStorage):
    """Files with mode 0600 that are replaced atomically: readers never see half a file."""

    def _save(self, name, content):
        path = Path(self.path(name))
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "wb") as output:
                shutil.copyfileobj(content, output)
            os.replace(temporary, path)
        except BaseException:
            os.unlink(temporary)
            raise
        return name
