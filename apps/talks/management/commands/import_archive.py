"""Import a prepared archive of earlier talks for one account. Sends nothing anywhere.

Format and use: docs/betrieb.md. Do not run it twice at the same time.
"""

import hashlib
import json
import shutil
import time
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from apps.talks import dates, importer, publishing, storage
from apps.talks.models import DeletedOrigin, Origin, Talk, Version

SERVICES = {"slideshare-archive/1": "Slideshare"}


class Rejected(Exception):
    """This talk cannot be imported; the others can."""


class Command(BaseCommand):
    help = "Import an archive of earlier talks for one existing account."

    def add_arguments(self, parser):
        parser.add_argument("directory", type=Path, help="directory with manifest.json and pdf/")
        parser.add_argument("--owner", required=True, help="existing account, name@domain")
        parser.add_argument("--only", nargs="+", metavar="ID", help="import only these talks")
        parser.add_argument("--publish", action="store_true", help="publish; needs the owner's consent")
        parser.add_argument("--dry-run", action="store_true", help="check everything, change nothing")

    def handle(self, *args, directory, owner, only, publish, dry_run, **options):
        manifest = self._manifest(directory)
        try:
            user = get_user_model().objects.get(username=owner)
        except get_user_model().DoesNotExist as error:
            raise CommandError(f"No account {owner}. It has to sign in once first.") from error
        entries = manifest["talks"]
        if only:
            if missing := set(only) - {entry.get("id") for entry in entries}:
                raise CommandError(f"Not in the archive: {', '.join(sorted(missing))}")
            entries = [entry for entry in entries if entry["id"] in only]
        # Old talks first, so that "Meine Vorträge" keeps their order.
        entries = sorted(entries, key=lambda entry: str(entry.get("talk_date")))

        likely, failed = [], 0
        for entry in entries:
            name = f"{entry.get('id')} {str(entry.get('title'))[:60]}"
            started = time.monotonic()
            try:
                values = _check(directory, entry, manifest)
                result = self._import(user, values, publish, dry_run)
            except Rejected as error:
                failed += 1
                self.stdout.write(f"FAILED  {name}: {error}")
                continue
            seconds = time.monotonic() - started
            self.stdout.write(f"{result:<9} {entry['talk_date'] or '-':<10} {name} ({seconds:.0f} s)")
            if entry["talk_date_confidence"] == "likely":
                likely.append(f"  {entry['talk_date']}  {name}")
        if likely:
            self.stdout.write("Please check these dates, they are only likely:\n" + "\n".join(likely))
        self.stdout.write(f"{len(entries) - failed} of {len(entries)} talks without errors")
        if failed:
            raise CommandError(f"{failed} talks failed. Running the command again retries them.")

    def _manifest(self, directory: Path) -> dict:
        try:
            manifest = json.loads((directory / "manifest.json").read_text())
        except (OSError, ValueError) as error:
            raise CommandError(f"No readable manifest.json in {directory}") from error
        if not isinstance(manifest, dict) or manifest.get("format") not in SERVICES:
            raise CommandError(f"Unknown format, expected {', '.join(SERVICES)}")
        if not parse_datetime(str(manifest.get("collected_at"))) or not manifest.get("talks"):
            raise CommandError("The manifest is incomplete")
        return manifest

    def _import(self, user, values: dict, publish: bool, dry_run: bool) -> str:
        origin = Origin.objects.select_related("talk").filter(url=values["origin"]["url"]).first()
        if origin:
            talk = origin.talk
            if talk.owner_id != user.pk:
                raise Rejected("already imported for another account")
            if talk.withdrawn_at:
                return "withdrawn"
            if talk.current_id:
                return "exists"
            version = talk.versions.earliest("created_at")
        elif DeletedOrigin.objects.filter(url=values["origin"]["url"]).exists():
            return "deleted"
        if dry_run:
            return "draft" if origin else "new"
        if not origin:
            with transaction.atomic():
                talk = Talk.objects.create(owner=user)
                publishing.save_details(talk, **values["details"])
                Origin.objects.create(talk=talk, **values["origin"])
                version = Version.objects.create(
                    talk=talk, state=Version.State.PROCESSING, **values["version"]
                )
        if version.state != Version.State.READY:
            # New, failed, or left behind by an interrupted run.
            Version.objects.filter(pk=version.pk).update(state=Version.State.PROCESSING, error="")
            storage.version_dir(version).mkdir(parents=True, exist_ok=True, mode=0o700)
            shutil.copyfile(values["pdf"], storage.source_path(version))
            importer.process_version(version)
            if version.state != Version.State.READY:
                raise Rejected(version.error)
        if publish:
            try:
                publishing.publish(version)
            except publishing.ConsentMissing as names:
                raise Rejected(f"consent of co-speakers missing: {names}") from names
            return "published"
        return "draft"


def _check(directory: Path, entry: dict, manifest: dict) -> dict:
    """Return the values for the database, or explain what is wrong with the entry."""
    try:
        return _read(directory, entry, manifest)
    except (KeyError, TypeError, AttributeError) as error:
        raise Rejected(f"incomplete entry ({error!r})") from error


def _read(directory: Path, entry: dict, manifest: dict) -> dict:
    number, title = entry["id"], entry["title"].strip()
    if not (number.isascii() and number.isdecimal()):
        raise Rejected("the ID is not a number")
    tags = ", ".join(entry["tags"])
    limits = (
        ("title", title, 200),
        ("event", entry["event"], 200),
        ("description", entry["description"], 5000),
        ("tags", tags, 500),
        ("url", entry["url"], 500),
    )
    for name, value, limit in limits:
        if len(value) > limit:
            raise Rejected(f"{name} is longer than {limit} characters")
    if not title:
        raise Rejected("no title")
    if entry["language"] not in ("de", "en"):
        raise Rejected("unknown language")
    if not entry["url"].startswith("https://"):
        raise Rejected("the address does not start with https://")
    if entry["talk_date_confidence"] not in ("certain", "likely", "upload"):
        raise Rejected("unknown certainty of the date")
    date = ""  # only the upload is known: the origin says so
    if entry["talk_date_confidence"] != "upload":
        try:
            date = dates.parse(*entry["talk_date"].split("-"))
        except (dates.InvalidDate, TypeError) as error:
            raise Rejected(f"wrong date {entry['talk_date']}") from error
        if date != entry["talk_date"]:
            raise Rejected(f"wrong date {entry['talk_date']}")
    try:
        uploaded = parse_datetime(entry["uploaded_at"])
    except ValueError:
        uploaded = None
    if not uploaded or uploaded.tzinfo is None:
        raise Rejected("wrong upload time")
    numbers = {name: entry["stats"][name] for name in ("views", "likes", "downloads")}
    if any(type(value) is not int or value < 0 for value in numbers.values()):
        raise Rejected("wrong numbers of views, likes or downloads")

    pdf = directory / "pdf" / f"{number}.pdf"
    if not pdf.is_file():
        raise Rejected("the PDF is missing")
    if pdf.stat().st_size > settings.MAX_UPLOAD_BYTES:
        raise Rejected("the PDF is too large")
    with pdf.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != entry["pdf"]["sha256"]:
            raise Rejected("the PDF does not match its checksum")
    return {
        "pdf": pdf,
        "details": {
            "date": date,
            "event": entry["event"],
            "description": entry["description"],
            "tags": tags,
        },
        "version": {"title": title, "language": entry["language"], "source_name": f"{number}.pdf"},
        "origin": numbers
        | {
            "service": SERVICES[manifest["format"]],
            "url": entry["url"],
            "published_at": uploaded,
            "counted_at": parse_datetime(manifest["collected_at"]),
        },
    }
