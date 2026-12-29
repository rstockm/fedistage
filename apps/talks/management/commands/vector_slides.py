"""Request vector graphics for the published talks of one account, with the owner's consent."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.talks import vectors
from apps.talks.models import Version


class Command(BaseCommand):
    help = "Show the published slides of an account as vector graphics. The import worker makes them."

    def add_arguments(self, parser):
        parser.add_argument("--owner", required=True, help="existing account, name@domain")

    def handle(self, *args, owner, **options):
        user = get_user_model().objects.filter(username=owner).first()
        if user is None:
            raise CommandError(f"No account {owner}.")
        versions = Version.objects.filter(
            talk__owner=user, talk__withdrawn_at__isnull=True, state=Version.State.PUBLISHED
        )
        wanted = [version for version in versions if not vectors.exist(version)]
        for version in wanted:
            vectors.request(version)
        self.stdout.write(f"{len(wanted)} of {len(versions)} versions requested")
