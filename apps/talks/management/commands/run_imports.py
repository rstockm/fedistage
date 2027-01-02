"""Single long-running import worker (see ADR-0004). Run only one instance."""

import signal
import sys
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.talks import importer, interactions, vectors, videos
from apps.talks.models import Version

IDLE_SECONDS = 1


class Command(BaseCommand):
    help = "Process queued document imports."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="process all waiting imports and exit")

    def handle(self, *args, once=False, **options):
        # Jobs of an earlier worker that died are still marked as processing.
        Version.objects.filter(state=Version.State.PROCESSING).update(state=Version.State.QUEUED)
        if once:
            while importer.run_pending() or vectors.run_pending():
                pass
            return
        vectors.request_light()
        # Exit through Python on SIGTERM so that temporary directories are removed.
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
        try:
            while True:
                close_old_connections()
                found = (
                    importer.run_pending()
                    or vectors.run_pending()
                    or videos.refresh_one()
                    or interactions.refresh_one()
                )
                if not found:
                    time.sleep(IDLE_SECONDS)
        except KeyboardInterrupt:
            pass
