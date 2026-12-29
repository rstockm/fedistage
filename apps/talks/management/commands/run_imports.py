"""Single long-running import worker (see ADR-0004). Run only one instance."""

import signal
import sys
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.talks import importer, storage
from apps.talks.models import Version

IDLE_SECONDS = 1
CLEANUP_SECONDS = 3600


class Command(BaseCommand):
    help = "Process queued document imports."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="process all waiting imports and exit")

    def handle(self, *args, once=False, **options):
        # Jobs of an earlier worker that died are still marked as processing.
        Version.objects.filter(state=Version.State.PROCESSING).update(state=Version.State.QUEUED)
        self._clean_up()
        if once:
            while importer.run_pending():
                pass
            return
        # Exit through Python on SIGTERM so that temporary directories are removed.
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
        cleaned = time.monotonic()
        try:
            while True:
                close_old_connections()
                if time.monotonic() - cleaned > CLEANUP_SECONDS:
                    self._clean_up()
                    cleaned = time.monotonic()
                if not importer.run_pending():
                    time.sleep(IDLE_SECONDS)
        except KeyboardInterrupt:
            pass

    def _clean_up(self):
        waiting = Version.objects.filter(state__in=[Version.State.QUEUED, Version.State.PROCESSING])
        storage.remove_stale_uploads(waiting.values_list("pk", flat=True))
