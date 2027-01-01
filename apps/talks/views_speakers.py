"""The personal link of a co-speaker: preview and answer, without an account if they like (ADR-0021)."""

from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _

from . import access, publishing, storage
from .models import Speaker, Version


def private(view):
    """Whoever has the address sees the page: keep it out of caches and search engines."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        response = view(*args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response

    return wrapped


def _speaker(speaker_id) -> Speaker:
    return get_object_or_404(Speaker.objects.select_related("talk__owner", "talk__current"), pk=speaker_id)


def _preview(speaker) -> Version | None:
    """The draft before the first publication. Drafts of corrections stay private."""
    if speaker.talk.current_id or speaker.talk.withdrawn_at or speaker.state == Speaker.State.DECLINED:
        return None
    return speaker.talk.versions.filter(state=Version.State.READY).order_by("-created_at").first()


@private
def invitation(request, speaker_id):
    """Only a click answers: messengers fetch the address by themselves."""
    speaker = _speaker(speaker_id)
    if speaker.talk.withdrawn_at:
        return access.gone_response(request)
    acct = (request.session.get("identity") or {}).get("acct", "")
    here = reverse("invitation", args=[speaker.pk])
    sign_in = f"{reverse('login')}?{urlencode({'need': 'consent', 'next': here})}"
    reply = request.POST.get("answer")
    if reply == "link" and (not acct or request.POST.get("acct") != acct):
        return redirect(here)  # signed in differently by now: show the account first
    if reply in ("link", "name", "decline"):
        try:
            publishing.answer(speaker.pk, reply, acct)
        except Speaker.DoesNotExist:
            raise Http404 from None
        except publishing.AnswerRefused as error:
            messages.error(request, str(error))
        else:
            messages.success(request, _("Deine Antwort ist gespeichert."))
        return redirect(here)
    preview = _preview(speaker)
    context = {
        "speaker": speaker,
        "talk": speaker.talk,
        "preview": preview,
        "version": speaker.talk.current or preview,  # whose license is shown
        "slides": preview.slides.all() if preview else [],
        "owner": access.is_owner(request, speaker.talk),
        "locked": bool(speaker.acct) and speaker.acct.casefold() != acct.casefold(),
        "sign_in": sign_in,
    }
    return render(request, "talks/invitation.html", context)


@private
def preview_image(request, speaker_id, position):
    version = _preview(_speaker(speaker_id))
    path = storage.image_path(version, position) if version else None
    if not path or not path.is_file():
        raise Http404
    return FileResponse(path.open("rb"), content_type="image/png")
