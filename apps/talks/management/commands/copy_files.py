"""Copy presentation files between the stores. Nothing is deleted at the source."""

import hashlib

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.talks import storage
from apps.talks.models import Version

FINISHED = (Version.State.READY, Version.State.PUBLISHED)


class Command(BaseCommand):
    help = "Copy the files of all finished versions to another store and compare every copy."

    def add_arguments(self, parser):
        parser.add_argument("--from", dest="source", choices=["local", "s3"], required=True)
        parser.add_argument("--to", dest="target", choices=["local", "s3"], required=True)

    def handle(self, *args, source, target, **options):
        if source == target:
            raise CommandError("Source and target are the same.")
        if "s3" not in settings.STORAGES:
            raise CommandError("The S3 store is not configured (S3_BUCKET and the other settings).")
        self.source, self.target = source, target
        counts = {"copied": 0, "present": 0, "missing": 0}
        try:
            for version in Version.objects.filter(state__in=FINISHED).order_by("created_at"):
                for name, required in self._names(version):
                    result = self._copy(name)
                    if result == "missing":
                        if not required:
                            continue
                        self.stderr.write(f"Missing: {name}")
                    counts[result] += 1
        except storage.StorageUnavailable as error:
            raise CommandError(f"Stopped, run again to continue: {error.__cause__}") from None
        self.stdout.write(", ".join(f"{number} {result}" for result, number in counts.items()))
        waiting = Version.objects.filter(state__in=[Version.State.QUEUED, Version.State.PROCESSING]).count()
        if waiting:
            self.stdout.write(f"{waiting} imports are not finished; run again afterwards.")
        if counts["missing"]:
            raise CommandError(f"{counts['missing']} files are missing.")

    def _names(self, version):
        yield storage.source_name(version), True
        for position in version.slides.values_list("position", flat=True):
            yield storage.image_name(version, position), True
            yield storage.card_name(version, position), True
            yield storage.thumb_name(version, position), False  # made on request if missing

    def _copy(self, name) -> str:
        existing = self._digest(name, self.target)
        try:
            with storage.opened(name, self.source) as file:
                expected = hashlib.file_digest(file, "sha256").digest()
                if existing == expected:
                    return "present"
                file.seek(0)
                storage.save(name, file, self.target)
        except FileNotFoundError:
            # Imported after the switch: the file is only in the new store.
            return "present" if existing else "missing"
        if self._digest(name, self.target) != expected:
            storage.delete([name], self.target)
            raise CommandError(f"The copy differs and was removed: {name}")
        return "copied"

    def _digest(self, name, store) -> bytes | None:
        try:
            with storage.opened(name, store) as file:
                return hashlib.file_digest(file, "sha256").digest()
        except FileNotFoundError:
            return None
