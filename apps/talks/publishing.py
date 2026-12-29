"""Publishing and withdrawal. The only places that change what the public can see."""

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from . import search
from .models import Talk, Version


class NotPublishable(Exception):
    pass


@transaction.atomic
def publish(version: Version) -> Version:
    talk = Talk.objects.get(pk=version.talk_id)
    version = Version.objects.get(pk=version.pk)
    if talk.withdrawn_at or version.state != Version.State.READY:
        raise NotPublishable
    highest = talk.versions.aggregate(n=Max("number"))["n"] or 0
    version.number = highest + 1
    version.state = Version.State.PUBLISHED
    version.published_at = timezone.now()
    version.save()
    talk.current = version
    talk.save(update_fields=["current"])
    search.index_version(version)
    return version


@transaction.atomic
def save_details(talk: Talk, date: str, event: str, description: str, tags: str) -> None:
    """Store the details of all versions. `date` comes from `dates.parse`."""
    talk.date = date
    talk.event = " ".join(event.split())[:200]
    talk.description = description.replace("\r\n", "\n").strip()[:5000]
    names = dict.fromkeys(" ".join(tag.split()) for tag in tags[:500].split(","))
    talk.tags = ", ".join(name for name in names if name)[:500]
    talk.save(update_fields=["date", "event", "description", "tags"])
    # Ask the database: the talk may have been withdrawn since it was loaded.
    public = Talk.objects.filter(pk=talk.pk, withdrawn_at__isnull=True, current__isnull=False).first()
    if public:
        search.index_version(public.current)


@transaction.atomic
def withdraw(talk: Talk) -> None:
    Talk.objects.filter(pk=talk.pk, withdrawn_at__isnull=True).update(withdrawn_at=timezone.now())
    search.remove_talk(talk.pk)
