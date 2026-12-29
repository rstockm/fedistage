"""Upload, private preview and management for the owner."""

import logging
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dates import MONTHS
from django.utils.translation import gettext as _

from . import access, dates, publishing, storage
from .models import MaterialOffer, Talk, Version

log = logging.getLogger(__name__)

SUFFIXES = (".pdf", ".pptx", ".odp")


def _own_version(request, version_id) -> Version:
    return get_object_or_404(Version.objects.select_related("talk"), pk=version_id, talk__owner=request.user)


def _accept_upload(request, talk=None) -> Version | None:
    upload = request.FILES.get("file")
    if not upload or Path(upload.name).suffix.lower() not in SUFFIXES:
        messages.error(request, _("Bitte eine PDF-, PPTX- oder ODP-Datei wählen."))
        return None
    if upload.size > settings.MAX_UPLOAD_BYTES:
        messages.error(request, _("Die Datei ist größer als 100 MiB."))
        return None
    title = request.POST.get("title", "").strip() or Path(upload.name).stem.replace("-", " ").strip()
    language = request.POST.get("language", "de")
    version = Version(
        talk=talk or Talk(owner=request.user),
        title=title[:200],
        language=language if language in ("de", "en") else "de",
        source_name=upload.name[-255:],
    )
    # The file first: if this fails or the process is killed, no draft is left behind.
    try:
        storage.accept(version, upload.chunks())
    except OSError:
        log.exception("Upload could not be saved")
        messages.error(
            request, _("Die Datei konnte nicht gespeichert werden. Bitte später erneut versuchen.")
        )
        return None
    with transaction.atomic():
        if not talk:
            version.talk.save()
        version.save()
    return version


def _details(request, talk) -> dict:
    """Values for the details form: what is stored, or what was just entered."""
    form = {"months": MONTHS.items(), "error": ""}
    if request.method == "POST":
        names = ("day", "month", "year", "event", "description", "tags")
        return form | {name: request.POST.get(name, "") for name in names}
    stored = {"event": talk.event, "description": talk.description, "tags": talk.tags}
    return form | dates.fields(talk.date) | stored


def _save_details(form: dict, talk) -> bool:
    try:
        date = dates.parse(form["year"], form["month"], form["day"])
    except dates.InvalidDate as error:
        form["error"] = str(error)
        return False
    publishing.save_details(talk, date, form["event"], form["description"], form["tags"])
    return True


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
    context = {"title": request.POST.get("title", ""), "language": request.POST.get("language", "de")}
    return render(request, "talks/upload.html", context)


@login_required
def draft(request, version_id):
    version = _own_version(request, version_id)
    if version.state == Version.State.PUBLISHED:
        return redirect("manage", version.talk_id)
    # Details apply to all versions: once the talk is public, they are only edited there.
    details = None if version.talk.current_id else _details(request, version.talk)
    if request.method == "POST" and version.state == Version.State.READY:
        version.title = request.POST.get("title", "").strip()[:200] or version.title
        version.save(update_fields=["title"])
        for slide in version.slides.all():
            alt = request.POST.get(f"alt-{slide.position}", "").strip()[:1000]
            if alt != slide.alt_text:
                slide.alt_text = alt
                slide.save(update_fields=["alt_text"])
        if details and not _save_details(details, version.talk):
            return render(request, "talks/draft.html", _draft_context(version, details), status=400)
        if "publish" in request.POST:
            if not request.POST.get("rights"):
                messages.error(request, _("Bitte bestätige, dass du die Inhalte veröffentlichen darfst."))
            else:
                publishing.publish(version)
                messages.success(request, _("Dein Vortrag ist online."))
                return redirect("talk", version.talk_id)
        else:
            messages.success(request, _("Entwurf gespeichert."))
        return redirect("draft", version.pk)
    return render(request, "talks/draft.html", _draft_context(version, details))


def _draft_context(version, details) -> dict:
    return {"version": version, "slides": version.slides.all(), "details": details}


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
    try:
        content = storage.read(storage.image_name(version, position))
    except FileNotFoundError:
        raise Http404 from None
    except storage.StorageUnavailable:
        return access.unavailable_response()
    response = HttpResponse(content, content_type="image/png")
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
def mine(request):
    talks = (
        Talk.objects.filter(owner=request.user, withdrawn_at__isnull=True)
        .select_related("current")
        .prefetch_related("versions")
        .order_by("-created_at")
    )
    entries = [
        {
            "talk": talk,
            "drafts": [v for v in talk.versions.all() if v.state != Version.State.PUBLISHED],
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
    if request.method == "POST" and "details" in request.POST and details:
        if _save_details(details, talk):
            messages.success(request, _("Angaben gespeichert."))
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
        "versions": talk.versions.order_by("-number", "-created_at"),
        "offers": talk.offers.select_related("slide__version").order_by("state", "-created_at"),
        "announcement": request.session.get("drafts", {}).get(f"announce:{talk.pk}")
        or (f"{talk.current.title}\n{settings.PUBLIC_ORIGIN}/p/{talk.pk}/" if talk.current else ""),
    }
    status = 400 if details and details["error"] else 200
    return render(request, "talks/manage.html", context, status=status)
