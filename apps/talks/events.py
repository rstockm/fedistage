"""Events that several talks share, and who may change them."""

from django.db import transaction
from django.utils.translation import gettext as _

from . import search
from .models import Event, Talk


class NameTaken(Exception):
    pass


def clean_name(name: str) -> str:
    return " ".join(name.split())[:200]


def key(name: str) -> str:
    return clean_name(name).casefold()[:400]


def named(name: str) -> Event | None:
    """The event of this name, created if it is new."""
    name = clean_name(name)
    if not name:
        return None
    return Event.objects.get_or_create(key=key(name), defaults={"name": name})[0]


def public_talks(event):
    return event.talks.filter(withdrawn_at__isnull=True, current__isnull=False)


def is_admin(request) -> bool:
    """The administrator role, granted by `manage.py set_admin` (ADR 0015)."""
    return request.user.is_authenticated and request.user.is_staff


def can_edit(request, event) -> bool:
    """Admins, and everyone with a published talk at this event. A draft is not enough."""
    if is_admin(request):
        return True
    return request.user.is_authenticated and public_talks(event).filter(owner=request.user).exists()


@transaction.atomic
def update(event: Event, values: dict, user, *, admin: bool = False) -> Event:
    """Store the data of an event. A new name also reaches its talks and the search.

    Only admins may take the name of another event: both then become one.
    """
    name = clean_name(values["name"]) or event.name
    other = Event.objects.filter(key=key(name)).exclude(pk=event.pk).first()
    # One of drafts or typos only gives way quietly: its name may be private, and nobody uses it.
    public = bool(other) and public_talks(other).exists()
    if public and not admin:
        raise NameTaken(_("Eine Veranstaltung mit diesem Namen gibt es schon."))
    if other:
        # The other one gives way: its talks join, and its data fills the gaps.
        for field in ("start", "end", "place", "website", "hashtag", "wikidata_id"):
            values[field] = values.get(field) or (getattr(other, field) if public else "")
        Talk.objects.filter(occasion=other).update(occasion=event)
        other.delete()
    for field, value in values.items():
        setattr(event, field, value)
    event.name, event.key, event.updated_by = name, key(name), user
    event.save()
    talks = Talk.objects.filter(occasion=event).exclude(event=name)
    changed = list(talks.values_list("pk", flat=True))
    talks.update(event=name)
    for talk in Talk.objects.filter(pk__in=changed, withdrawn_at__isnull=True, current__isnull=False):
        search.index_version(talk.current)
    return event
