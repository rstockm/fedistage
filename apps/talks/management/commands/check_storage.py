"""Try the store for presentation files before relying on it."""

import secrets

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.talks import storage


class Command(BaseCommand):
    help = "Write, read and delete a test file; for S3 also check that the bucket is private."

    def add_arguments(self, parser):
        parser.add_argument("--store", choices=["local", "s3"], default=settings.FILES_STORAGE)

    def handle(self, *args, store, **options):
        if store not in settings.STORAGES:
            raise CommandError("The S3 store is not configured (S3_BUCKET and the other settings).")
        name = f"check/{secrets.token_hex(16)}.txt"
        content = secrets.token_bytes(32)
        try:
            self._check_missing(name, store)
            try:
                storage.save(name, content, store)
                with storage.opened(name, store) as file:
                    if file.read() != content:
                        raise CommandError("The store returned different content.")
                public = storage.is_public(name, store)
            finally:
                storage.delete([name], store)
            self._check_missing(name, store)
        except storage.StorageUnavailable as error:
            # The cause may name bucket and key ID, but never the secret.
            raise CommandError(f"The store failed: {error.__cause__}") from None
        if public:
            raise CommandError("The bucket is public: everyone can read drafts and withdrawn talks.")
        self.stdout.write(f"{store}: writing, reading and deleting work.")
        if store == "s3":
            self.stdout.write(
                "Reading without credentials is refused. Website access cannot be seen from here."
            )

    def _check_missing(self, name, store):
        try:
            with storage.opened(name, store):
                raise CommandError("The test file exists although it should not.")
        except FileNotFoundError:
            pass
