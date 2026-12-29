"""Pages of events: public view, and editing for those who spoke there."""

import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from apps.fedi.conversation import safe_url
from apps.fedi.errors import FediError

from . import dates, events, hashtags, suggest, wikidata
from .models import Event
from .views_public import _published

FIELDS = ("name", "start", "end", "place", "website", "hashtag", "wikidata_id")


def event_page(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    talks = _published().filter(occasion=event)
    editable = events.can_edit(request, event)
    # The name of an event of drafts only is private.
    if not talks and not events.is_admin(request):
        raise Http404
    identity = request.session.get("identity") or {}
    context = {
        "event": event,
        "talks": talks,
        "editable": editable,
        "start": dates.label(event.start) if event.start else "",
        "end": dates.label(event.end) if event.end and event.end != event.start else "",
        "hashtag_url": hashtags.page_url(
            event.hashtag, identity.get("base", ""), *(t.status_base for t in talks)
        ),
    }
    return render(request, "talks/event.html", context)


def _date(text: str) -> str:
    """`2025`, `2025-03`, `2025-03-25` or written out, like "25.3.2025"."""
    text = text.strip()
    if not text:
        return ""
    if re.fullmatch(r"\d{4}(-\d\d?){0,2}", text):
        return dates.parse(*text.split("-"))
    if found := suggest.date(text):
        return found
    raise dates.InvalidDate(_("Dieses Datum wurde nicht erkannt. Zum Beispiel 2025 oder 25.3.2025."))


def _checked(form: dict) -> dict:
    """The values to store; raises ValueError with a message for the person."""
    values = {name: " ".join(form[name].split()) for name in ("name", "place")}
    values["place"] = values["place"][:200]
    if not values["name"]:
        raise ValueError(_("Bitte gib einen Namen an."))
    values["start"], values["end"] = _date(form["start"]), _date(form["end"])
    start, end = values["start"], values["end"]
    precision = min(len(start), len(end))
    if start and end and end[:precision] < start[:precision]:
        raise ValueError(_("Das Ende liegt vor dem Beginn."))
    website = form["website"].strip()
    if website and (len(website) > 500 or not website.startswith("https://") or not safe_url(website)):
        raise ValueError(_("Die Website braucht eine Adresse mit https."))
    values["website"] = website
    values["hashtag"] = hashtags.clean(form["hashtag"])
    qid = form["wikidata_id"].strip()
    values["wikidata_id"] = qid if re.fullmatch(r"Q[1-9]\d{0,11}", qid) else ""
    return values


def _taken_over(candidate) -> dict:
    """What Wikidata knows replaces the fields; the name stays as the speakers wrote it."""
    values = {name: getattr(candidate, name) for name in ("start", "end", "place", "website", "hashtag")}
    taken = {name: value for name, value in values.items() if value} | {"wikidata_id": candidate.id}
    if candidate.start:
        taken["end"] = candidate.end  # never the end of another edition
    return taken


@login_required
def event_edit(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    if not events.can_edit(request, event):
        raise PermissionDenied
    error = ""
    if request.method == "POST":
        form = {name: request.POST.get(name, "") for name in FIELDS}
        try:
            events.update(event, _checked(form), request.user, admin=events.is_admin(request))
        except (ValueError, events.NameTaken) as problem:
            error = str(problem)
        else:
            messages.success(request, _("Veranstaltung gespeichert."))
            return redirect("event", event.pk)
    else:
        form = {name: getattr(event, name) for name in FIELDS}
    query = request.GET.get("suche", "").strip()
    found, searched = [], False
    # Only on request: nothing is asked from Wikidata until the person presses a button.
    if request.method == "GET" and (query or request.GET.get("wikidata")):
        language = request.LANGUAGE_CODE[:2]
        try:
            if qid := request.GET.get("wikidata"):
                if candidate := wikidata.get(qid, language):
                    form |= _taken_over(candidate)
                    messages.info(request, _("Angaben aus Wikidata eingesetzt. Bitte prüfen und speichern."))
            else:
                found, searched = wikidata.search(query, language), True
        except FediError as problem:
            error = str(problem)
    context = {
        "event": event,
        "form": form,
        "error": error,
        "query": query or event.name,
        "found": found,
        "searched": searched,
    }
    return render(request, "talks/event_edit.html", context, status=400 if error else 200)
