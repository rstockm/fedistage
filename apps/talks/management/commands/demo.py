"""Create the invented demo talk through the real import pipeline. Local use only."""

import shutil

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import gettext as _

from apps.talks import importer, storage
from apps.talks.models import Talk, Version
from apps.talks.publishing import publish

USERNAME = "demo@example.invalid"
TITLE = "Licht über dem Hackspace"
FILES = ["licht-ueber-dem-hackspace.pdf", "licht-ueber-dem-hackspace-v2.pdf"]


class Command(BaseCommand):
    help = "Create the demo talk with two published versions."

    def handle(self, *args, **options):
        if settings.PRODUCTION:
            raise CommandError(_("Die Demo kann im Produktivbetrieb nicht angelegt werden."))
        user, created = get_user_model().objects.get_or_create(
            username=USERNAME, defaults={"email": USERNAME}
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])

        talk = (
            Talk.objects.filter(owner=user, withdrawn_at=None, versions__title=TITLE)
            .order_by("created_at")
            .first()
        ) or Talk.objects.create(owner=user)
        # Remove leftovers of an interrupted or failed run.
        for draft in talk.versions.filter(number=None):
            shutil.rmtree(storage.version_dir(draft), ignore_errors=True)
            draft.delete()
        for name in FILES[talk.versions.count() :]:
            self._add_version(talk, name)
        self.stdout.write(f"/p/{talk.id}/")

    def _add_version(self, talk, name):
        version = Version.objects.create(
            talk=talk,
            title=TITLE,
            license="by-sa-4.0",
            source_name=name,
            state=Version.State.PROCESSING,
        )
        storage.version_dir(version).mkdir(parents=True, exist_ok=True, mode=0o700)
        shutil.copyfile(settings.BASE_DIR / "demo" / name, storage.source_path(version))
        importer.process_version(version)
        if version.state != Version.State.READY:
            raise CommandError(version.error)
        publish(version)
