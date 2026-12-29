"""Grant or revoke the administrator role, see ADR 0015."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Make an existing account an administrator."

    def add_arguments(self, parser):
        parser.add_argument("account", help="existing account, name@domain")
        parser.add_argument("--remove", action="store_true", help="revoke the role")

    def handle(self, *args, account, remove, **options):
        if not get_user_model().objects.filter(username=account).update(is_staff=not remove):
            raise CommandError(f"No account {account}. It has to sign in once first.")
        self.stdout.write(f"{account} is {'no longer' if remove else 'now'} an administrator")
