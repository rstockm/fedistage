"""Publishing, withdrawal and deletion. The only places that change what the public can see."""

import logging
import shutil

from django.conf import settings
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from django.utils.translation import gettext as _

from . import events, search, storage, vectors
from .models import DeletedOrigin, Origin, Speaker, Talk, Version

log = logging.getLogger(__name__)
MAX_SPEAKERS = 10


class NotPublishable(Exception):
    pass


class ConsentMissing(NotPublishable):
    """Carries the names of the co-speakers who are open or declined."""

    def __init__(self, names: list[str]):
        super().__init__(", ".join(names))


class AnswerRefused(Exception):
    """Carries a message for the person who answers."""


class Outdated(Exception):
    """The version to correct is not the current one any more."""


@transaction.atomic
def publish(version: Version) -> Version:
    talk = Talk.objects.get(pk=version.talk_id)
    version = Version.objects.get(pk=version.pk)
    if talk.withdrawn_at or version.state != Version.State.READY:
        raise NotPublishable
    missing = talk.speakers.exclude(state__in=Speaker.PUBLIC).values_list("name", flat=True)
    if missing:
        raise ConsentMissing(list(missing))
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
def save_details(
    talk: Talk,
    date: str,
    event: str,
    description: str,
    tags: str,
    hashtag: str | None = None,
    subtitle: str | None = None,
) -> None:
    """Store the details of all versions. `date` comes from `dates.parse`, `hashtag` from `hashtags.clean`.

    Without `hashtag` or `subtitle` the stored one stays.
    """
    talk.date = date
    talk.occasion = events.named(event)
    talk.event = talk.occasion.name if talk.occasion else ""
    talk.description = description.replace("\r\n", "\n").strip()[:5000]
    names = dict.fromkeys(" ".join(tag.split()) for tag in tags[:500].split(","))
    talk.tags = ", ".join(name for name in names if name)[:500]
    talk.hashtag = talk.hashtag if hashtag is None else hashtag
    talk.subtitle = talk.subtitle if subtitle is None else " ".join(subtitle.split())[:200]
    talk.save(update_fields=["subtitle", "date", "event", "occasion", "description", "tags", "hashtag"])
    _reindex(talk.pk)


def _reindex(talk_id) -> None:
    # Ask the database: the talk may have been withdrawn since it was loaded.
    public = Talk.objects.filter(pk=talk_id, withdrawn_at__isnull=True, current__isnull=False).first()
    if public:
        search.index_version(public.current)


@transaction.atomic
def add_speaker(talk: Talk, name: str) -> bool:
    """False if the talk has too many already."""
    if talk.speakers.count() >= MAX_SPEAKERS:
        return False
    Speaker.objects.create(talk=talk, name=name)
    return True


@transaction.atomic
def remove_speaker(talk: Talk, speaker_id) -> None:
    talk.speakers.filter(pk=speaker_id).delete()
    _reindex(talk.pk)


@transaction.atomic
def vouch(talk: Talk, speaker_id) -> bool:
    """The owner confirms an agreement given in person. Never overrides an answer."""
    still_open = talk.speakers.filter(pk=speaker_id, state=Speaker.State.OPEN)
    done = still_open.update(state=Speaker.State.VOUCHED, answered_at=timezone.now())
    _reindex(talk.pk)
    return bool(done)


@transaction.atomic
def answer(speaker_id, reply: str, acct: str) -> None:
    """The answer through the personal link: `link` the account `acct`, `name` only, or `decline`.

    `acct` is the confirmed identity of the browser, or empty. Raises `AnswerRefused`.
    """
    person = Speaker.objects.select_related("talk__owner").get(pk=speaker_id)
    if person.acct and person.acct.casefold() != acct.casefold():
        raise AnswerRefused(_("Diese Antwort kann nur @%(acct)s ändern.") % {"acct": person.acct})
    person.state = Speaker.State.DECLINED if reply == "decline" else Speaker.State.AGREED
    if reply == "link":
        others = person.talk.speakers.exclude(pk=person.pk).values_list("acct", flat=True)
        if acct.casefold() in {other.casefold() for other in (person.talk.owner.username, *others)}:
            raise AnswerRefused(_("@%(acct)s ist bei diesem Vortrag schon genannt.") % {"acct": acct})
        person.acct = acct
    elif reply == "name":
        person.acct = ""
    person.answered_at = timezone.now()
    person.save(update_fields=["state", "acct", "answered_at"])
    _reindex(person.talk_id)


def correct(
    talk: Talk,
    version_id: str,
    *,
    title: str = "",
    language: str = "",
    license: str = "",
    alts: dict[int, str] | None = None,
) -> None:
    """Correct the current version without a new one. Empty values stay; `alts` is by slide position.

    `version_id` is the version the person had in front of them.
    """
    # Ask the database: another tab may have published or withdrawn since the talk was loaded.
    public = Talk.objects.filter(pk=talk.pk, withdrawn_at__isnull=True).select_related("current").first()
    version = public.current if public else None
    if not version or str(version.pk) != version_id:
        raise Outdated
    drafts = talk.versions.exclude(state=Version.State.PUBLISHED)
    for field, value in (("title", title.strip()[:200]), ("language", language), ("license", license)):
        old = getattr(version, field)
        if value and value != old:
            # A draft copied the old value; publishing it must not bring the mistake back.
            drafts.filter(**{field: old}).update(**{field: value})
            setattr(version, field, value)
    version.save(update_fields=["title", "language", "license"])
    for slide in version.slides.filter(position__in=alts or {}):
        alt = alts[slide.position].strip()[:1000]
        if alt != slide.alt_text:
            slide.alt_text = alt
            slide.save(update_fields=["alt_text"])
    search.index_version(version)


@transaction.atomic
def withdraw(talk: Talk) -> None:
    Talk.objects.filter(pk=talk.pk, withdrawn_at__isnull=True).update(withdrawn_at=timezone.now())
    search.remove_talk(talk.pk)


def _remember_origin(talk_id) -> None:
    for url in Origin.objects.filter(talk_id=talk_id).values_list("url", flat=True):
        DeletedOrigin.objects.get_or_create(url=url)


def delete_talk(talk: Talk) -> bool:
    """Delete a talk with everything that belongs to it. False if files could not be removed.

    The import worker notices that the versions are gone and stops.
    """
    with transaction.atomic():
        search.remove_talk(talk.pk)
        _remember_origin(talk.pk)
        versions = list(Version.objects.filter(talk_id=talk.pk))
        Talk.objects.filter(pk=talk.pk).delete()
    try:
        for version in versions:
            vectors.remove(version)
        directory = settings.FILES_DIR / str(talk.pk)
        try:
            shutil.rmtree(directory)
        except OSError:  # a worker or a request may just have written into it
            shutil.rmtree(directory)
    except FileNotFoundError:
        pass
    except OSError:
        log.error("Files of deleted talk %s remain", talk.pk)
        return False
    return True


def discard(version: Version) -> bool:
    """Delete an unpublished version and its files. False if the talk went with it.

    The import worker notices that the version is gone and stops.
    """
    directory = storage.version_dir(version)
    with transaction.atomic():
        Version.objects.filter(pk=version.pk).exclude(state=Version.State.PUBLISHED).delete()
        remains = Version.objects.filter(talk_id=version.talk_id).exists()
        if not remains:
            _remember_origin(version.talk_id)
            Talk.objects.filter(pk=version.talk_id).delete()
    if not Version.objects.filter(pk=version.pk).exists():
        shutil.rmtree(directory, ignore_errors=True)
        if not remains:
            shutil.rmtree(directory.parent, ignore_errors=True)
    return remains
