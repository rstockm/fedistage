"""Upload, private preview and management for the owner."""

import shutil
from collections import Counter
from pathlib import Path
from uuid import UUID

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dates import MONTHS
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from . import dates, hashtags, licenses, publishing, storage, suggest, vectors
from .access import known_talks
from .models import MaterialOffer, Speaker, Talk, Version
from .views_public import vector_response

SUFFIXES = (".pdf", ".pptx", ".odp", ".key")
LANGUAGES = ("de", "en")
ANNOUNCEMENT = 450  # characters, as in the form and in views_actions.announce


def _own_version(request, version_id) -> Version:
    return get_object_or_404(Version.objects.select_related("talk"), pk=version_id, talk__owner=request.user)


def _last_license(versions) -> str:
    """The license of the newest upload for which one was chosen; empty if there is none."""
    chosen = versions.exclude(license="").order_by("-created_at")
    return chosen.values_list("license", flat=True).first() or ""


def _license_form(chosen: str, **more) -> dict:
    """Context for `_license.html`."""
    return {"licenses": licenses.ALL, "license_elements": licenses.ELEMENTS, "license_chosen": chosen} | more


def _accept_upload(request, talk=None) -> Version | None:
    upload = request.FILES.get("file")
    if not upload or Path(upload.name).suffix.lower() not in SUFFIXES:
        messages.error(request, _("Bitte eine PDF-, PPTX-, ODP- oder Keynote-Datei wählen."))
        return None
    if upload.size > settings.MAX_UPLOAD_BYTES:
        messages.error(request, _("Die Datei ist größer als 100 MiB."))
        return None
    # A new version keeps what is known; a new talk gets suggestions from the file, see importer.
    previous = None
    if talk:
        ready = talk.versions.filter(state=Version.State.READY).order_by("-created_at")
        previous = talk.current or ready.first()
    source_name = upload.name[-255:]
    language = request.LANGUAGE_CODE[:2]
    version = Version(
        talk=talk or Talk.objects.create(owner=request.user),
        title=previous.title if previous else suggest.file_title(source_name),
        language=previous.language if previous else language if language in LANGUAGES else "de",
        source_name=source_name,
        state=Version.State.PROCESSING,  # hidden from the worker until the file is stored
    )
    version.save()
    storage.version_dir(version).mkdir(parents=True, mode=0o700)
    with storage.source_path(version).open("xb") as target:
        for chunk in upload.chunks():
            target.write(chunk)
    if not Version.objects.filter(pk=version.pk).update(state=Version.State.QUEUED):
        # Cancelled in another tab while the file was still being stored.
        shutil.rmtree(storage.version_dir(version), ignore_errors=True)
        messages.info(request, _("Die Verarbeitung ist abgebrochen, die Datei ist gelöscht."))
        return None
    version.state = Version.State.QUEUED
    return version


def _known(user) -> dict:
    """Events and tags to choose from, most used first. Other people's drafts stay private."""
    events, tags = Counter(), Counter()
    for event, names in known_talks(user.pk).values_list("event", "tags"):
        events.update([event] if event else [])
        tags.update(name for name in names.split(", ") if name)
    order = lambda item: (-item[1], item[0].casefold())  # noqa: E731
    return {"events": sorted(events.items(), key=order), "tag_options": sorted(tags.items(), key=order)}


def _suggestions(talk, title: str) -> list[str]:
    return hashtags.suggest(title, talk.occasion.hashtag if talk.occasion else "")


def _announcement(talk) -> str:
    """Title, subtitle, address and the hashtags of talk and event."""
    if not talk.current:
        return ""
    event_tag = talk.occasion.hashtag if talk.occasion else ""
    tags = {tag.casefold(): f"#{tag}" for tag in (talk.hashtag, event_tag) if tag}
    people = [f"@{person.acct}" if person.acct else person.name for person in talk.co_speakers]
    rest = [f"{settings.PUBLIC_ORIGIN}/p/{talk.pk}/", " ".join(tags.values())]
    subtitle = talk.subtitle
    while True:
        together = _("Mit %(names)s") % {"names": ", ".join(people)} if people else ""
        text = "\n".join(line for line in (talk.current.title, subtitle, together, *rest) if line)
        if len(text) <= ANNOUNCEMENT or not (subtitle or people):
            return text
        # Neither the address nor a mention must be cut off: first the subtitle goes, then single names.
        if subtitle:
            subtitle = ""
        else:
            people.pop()


def _details(request, talk) -> dict:
    """Values for the details form: what is stored, or what was just entered."""
    form = {"months": MONTHS.items(), "error": ""} | _known(request.user)
    if request.method == "POST":
        names = ("subtitle", "day", "month", "year", "event", "event_was", "description", "tags", "hashtag")
        return form | {name: request.POST.get(name, "") for name in names}
    stored = {
        "subtitle": talk.subtitle,
        "event": talk.event,
        "event_was": talk.event,
        "description": talk.description,
        "tags": talk.tags,
        "hashtag": talk.hashtag,
    }
    return form | dates.fields(talk.date) | stored


def _save_details(form: dict, talk) -> bool:
    try:
        date = dates.parse(form["year"], form["month"], form["day"])
        hashtag = hashtags.clean(form["hashtag"])
    except (dates.InvalidDate, hashtags.InvalidHashtag) as error:
        form["error"] = str(error)
        return False
    # Left as it was shown: keep the event, even if someone renamed it in the meantime.
    event = talk.event if form["event"] == form["event_was"] else form["event"]
    publishing.save_details(talk, date, event, form["description"], form["tags"], hashtag, form["subtitle"])
    return True


def _save_speakers(request, talk) -> bool | None:
    """Apply the fields of `_speakers.html`: whether something changed, None if a name did not fit."""
    name = " ".join(request.POST.get("speaker_name", "").split())[:100]
    if name and not publishing.add_speaker(talk, name):
        messages.error(request, _("Mehr Mitvortragende passen nicht."))
        return None
    acted = bool(name)
    for field, action in (("speaker_remove", publishing.remove_speaker), ("speaker_vouch", publishing.vouch)):
        try:
            speaker_id = UUID(request.POST.get(field, ""))
        except ValueError:
            continue
        action(talk, speaker_id)
        acted = True
    return acted


def _speakers(talk) -> list[Speaker]:
    people = list(talk.speakers.all())
    for person in people:
        person.link = settings.PUBLIC_ORIGIN + reverse("invitation", args=[person.pk])
    return people


def _correct(request, talk) -> bool:
    """Store the corrections to title, language, license or image descriptions of the current version."""
    language, license = request.POST.get("language", ""), request.POST.get("license", "")
    if license not in licenses.BY_KEY or license == request.POST.get("license_was"):
        license = ""  # left as it was shown: an old tab must not bring back a license changed since
    alts = {
        position: request.POST[f"alt-{position}"]
        for position in talk.current.slides.values_list("position", flat=True)
        if f"alt-{position}" in request.POST
    }
    try:
        publishing.correct(
            talk,
            request.POST.get("version", ""),
            title=request.POST.get("title", ""),
            language=language if language in LANGUAGES else "",
            license=license,
            alts=alts,
        )
    except publishing.Outdated:
        return False
    return True


def _save_all(request, form: dict, talk) -> bool:
    """Details and corrections together, or nothing."""
    with transaction.atomic():
        if not _save_details(form, talk):
            return False
        if not _correct(request, talk):
            transaction.set_rollback(True)
            form["error"] = _outdated()
    if form["error"]:
        # Show the version that counts now: saving again must not bring back the title of the old one.
        talk.refresh_from_db()
        if talk.current:
            form |= {"title": talk.current.title, "language": talk.current.language}
            form["version"] = talk.current_id
            form["license"] = form["license_was"] = talk.current.license
        return False
    return True


def _correct_announcement(request, talk_id, old: tuple[str, str], new: tuple[str, str]) -> None:
    """An announcement kept while signing in follows the corrected title and subtitle."""
    drafts, key = request.session.get("drafts", {}), f"announce:{talk_id}"
    if old == new or not drafts.get(key):
        return
    lines = drafts[key].replace(old[0], new[0]).splitlines()
    if old[1]:
        lines = [new[1] if line == old[1] else line for line in lines if new[1] or line != old[1]]
    drafts[key] = "\n".join(lines)
    request.session.modified = True


def _outdated() -> str:
    return _(
        "Inzwischen gilt eine andere Fassung. Nichts wurde gespeichert, bitte prüfe die Angaben noch einmal."
    )


def _is_script(request) -> bool:
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _upload_result(request, version) -> JsonResponse:
    """Answer for the upload with a progress bar, which stays on the form if it fails."""
    if version:
        return JsonResponse({"next": reverse("draft", args=[version.pk])})
    errors = [str(message) for message in messages.get_messages(request)]
    return JsonResponse({"error": " ".join(errors)}, status=400)


@login_required
def upload(request):
    if request.method == "POST":
        version = _accept_upload(request)
        if _is_script(request):
            return _upload_result(request, version)
        if version:
            return redirect("draft", version.pk)
    return render(request, "talks/upload.html")


@login_required
def draft(request, version_id):
    version = _own_version(request, version_id)
    if version.state == Version.State.PUBLISHED:
        return redirect("manage", version.talk_id)
    # Details apply to all versions: once the talk is public, they are only edited there.
    details = None if version.talk.current_id else _details(request, version.talk)
    if details:
        details["suggestions"] = _suggestions(version.talk, version.title)
    if request.method == "POST" and version.state == Version.State.READY:
        version.title = request.POST.get("title", "").strip()[:200] or version.title
        language = request.POST.get("language")
        version.language = language if language in LANGUAGES else version.language
        if request.POST.get("license") in licenses.BY_KEY:
            version.license = request.POST["license"]
        version.save(update_fields=["title", "language", "license"])
        for slide in version.slides.all():
            alt = request.POST.get(f"alt-{slide.position}", "").strip()[:1000]
            if alt != slide.alt_text:
                slide.alt_text = alt
                slide.save(update_fields=["alt_text"])
        # Before publishing, so that nothing unwanted is public even for a moment.
        if request.POST.get("pictures_only"):
            vectors.remove(version)
        elif not vectors.exist(version):
            vectors.request(version)
        if details and not _save_details(details, version.talk):
            return render(request, "talks/draft.html", _draft_context(version, details), status=400)
        changed = _save_speakers(request, version.talk)
        if changed is None:
            return redirect("draft", version.pk)  # never publish without somebody just named
        if "publish" in request.POST:
            if not request.POST.get("rights"):
                messages.error(request, _("Bitte bestätige, dass du die Inhalte veröffentlichen darfst."))
            elif request.POST.get("license") not in licenses.BY_KEY:
                messages.error(request, _("Bitte wähle eine Lizenz."))  # never publish under an unseen one
            else:
                try:
                    publishing.publish(version)
                except publishing.ConsentMissing as missing:
                    text = _("Noch nicht veröffentlicht. Es fehlt die Zustimmung von: %(names)s")
                    messages.error(request, text % {"names": missing})
                    return redirect("draft", version.pk)
                messages.success(request, _("Dein Vortrag ist online."))
                return redirect("talk", version.talk_id)
        elif changed:
            return redirect(f"{reverse('draft', args=[version.pk])}#mitvortragende")
        else:
            messages.success(request, _("Entwurf gespeichert."))
        return redirect("draft", version.pk)
    return render(request, "talks/draft.html", _draft_context(version, details))


@login_required
@require_POST
def draft_cancel(request, version_id):
    version = _own_version(request, version_id)
    if version.state == Version.State.PUBLISHED:
        return redirect("manage", version.talk_id)
    talk_remains = publishing.discard(version)
    messages.success(request, _("Die Verarbeitung ist abgebrochen, die Datei ist gelöscht."))
    return redirect("manage", version.talk_id) if talk_remains else redirect("mine")


def _draft_context(version, details) -> dict:
    keynote = version.source_name.lower().endswith(".key")
    slides, sharp = list(version.slides.all()), vectors.positions(version)
    for slide in slides:
        slide.vector = slide.position in sharp
    # The preset is only shown; it is stored when the person saves or publishes it.
    last = _last_license(Version.objects.filter(talk__owner=version.talk.owner_id).exclude(pk=version.pk))
    chosen = version.license or _last_license(version.talk.versions) or last or licenses.PRESET
    return _license_form(chosen, license_again=not version.talk.current_id and chosen == last) | {
        "version": version,
        "slides": slides,
        "details": details,
        "speakers": _speakers(version.talk),
        "keynote": keynote,
        "vectors_failed": vectors.failed(version),
        "pictures_only": not sharp and not vectors.requested(version),
    }


@login_required
def draft_status(request, version_id):
    version = _own_version(request, version_id)
    data = {"state": version.state}
    if version.state == Version.State.PROCESSING and (progress := storage.import_progress(version)):
        data["done"], data["total"] = progress
    return JsonResponse(data)


@login_required
def draft_image(request, version_id, position):
    version = _own_version(request, version_id)
    path = storage.image_path(version, position)
    if not path.is_file():
        raise Http404
    response = FileResponse(path.open("rb"), content_type="image/png")
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
def draft_vector(request, version_id, position):
    response = vector_response(storage.vector_path(_own_version(request, version_id), position))
    response["Cache-Control"] = "private, no-store"
    return response


def _sharpness(versions) -> str:
    """How the published slides are shown: making, vector, failed or pictures."""
    if any(vectors.requested(version) for version in versions):
        return "making"
    if any(vectors.exist(version) for version in versions):
        return "vector"
    return "failed" if any(vectors.failed(version) for version in versions) else "pictures"


@login_required
def mine(request):
    talks = (
        Talk.objects.filter(owner=request.user)
        .select_related("current")
        .prefetch_related("versions", "speakers")
        .order_by("-created_at")
    )
    entries = [
        {
            "talk": talk,
            "drafts": [v for v in talk.versions.all() if v.state != Version.State.PUBLISHED],
            "declined": [p for p in talk.speakers.all() if p.state == Speaker.State.DECLINED],
        }
        for talk in talks
    ]
    pending = MaterialOffer.objects.filter(
        talk__owner=request.user, talk__withdrawn_at__isnull=True, state=MaterialOffer.State.PENDING
    ).select_related("talk__current", "slide__version")
    acct = (request.session.get("identity") or {}).get("acct", "")
    sent = MaterialOffer.objects.filter(sender_acct=acct).select_related("talk__current", "slide__version")
    return render(request, "talks/mine.html", {"entries": entries, "requests": pending, "sent": sent})


@login_required
def manage(request, talk_id):
    talk = get_object_or_404(Talk.objects.select_related("current"), pk=talk_id, owner=request.user)
    if talk.withdrawn_at:
        return render(request, "talks/gone.html", status=410)
    details = _details(request, talk) if talk.current else None
    if details:
        details["suggestions"] = _suggestions(talk, talk.current.title)
        details["version"] = request.POST.get("version", talk.current_id)
        details["title"] = request.POST.get("title", talk.current.title)
        details["language"] = request.POST.get("language", talk.current.language)
        entered = request.POST.get("license", "")
        details["license"] = entered if entered in licenses.BY_KEY else talk.current.license
        details["license_was"] = request.POST.get("license_was", talk.current.license)
    published = talk.versions.filter(state=Version.State.PUBLISHED)
    if request.method == "POST" and "sharpness" in request.POST:
        for version in published:
            if request.POST["sharpness"] == "pictures":
                vectors.remove(version)
            elif not vectors.exist(version):
                vectors.request(version)
        return redirect(f"{reverse('manage', args=[talk.pk])}#darstellung")
    if request.method == "POST" and "speakers" in request.POST:
        _save_speakers(request, talk)
        return redirect(f"{reverse('manage', args=[talk.pk])}#mitvortragende")
    if request.method == "POST" and "details" in request.POST and details:
        old = (talk.current.title, talk.subtitle)
        if _save_all(request, details, talk):
            title = Version.objects.get(pk=talk.current_id).title
            _correct_announcement(request, talk.pk, old, (title, talk.subtitle))
            messages.success(request, _("Angaben gespeichert."))
            return redirect("manage", talk.pk)
    elif request.method == "POST" and "alts" in request.POST and details:
        if _correct(request, talk):
            messages.success(request, _("Bildbeschreibungen gespeichert."))
        else:
            messages.error(request, _outdated())
        return redirect("manage", talk.pk)
    elif request.method == "POST":
        if "withdraw" in request.POST:
            if not request.POST.get("confirm"):
                messages.error(request, _("Bitte bestätige den Rückzug."))
                return redirect("manage", talk.pk)
            publishing.withdraw(talk)
            messages.success(request, _("Der Vortrag ist zurückgezogen."))
            return redirect("mine")
        version = _accept_upload(request, talk)
        if _is_script(request):
            return _upload_result(request, version)
        return redirect("draft", version.pk) if version else redirect("manage", talk.pk)
    context = {
        "talk": talk,
        "details": details,
        "speakers": _speakers(talk),
        "sharpness": _sharpness(published),
        "versions": talk.versions.order_by("-number", "-created_at"),
        "offers": talk.offers.select_related("slide__version").order_by("state", "-created_at"),
        "announcement": request.session.get("drafts", {}).get(f"announce:{talk.pk}") or _announcement(talk),
    }
    if details:
        context |= _license_form(
            details["license"], license_was=talk.current.terms, license_shown=details["license_was"]
        )
    status = 400 if details and details["error"] else 200
    return render(request, "talks/manage.html", context, status=status)
