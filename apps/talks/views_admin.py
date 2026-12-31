"""Deletion of talks and the administration area of talks and events, see ADR 0015 and 0017."""

from functools import wraps

from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from . import access, events, publishing
from .models import Event, SlidePost, Talk


def admin_only(view):
    """Others learn nothing, not even that the address exists."""

    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_staff):
            raise Http404
        return view(request, *args, **kwargs)

    return guarded


def _title(talk) -> str:
    if talk.current:
        return talk.current.title
    versions = sorted(talk.versions.all(), key=lambda version: version.created_at)
    return versions[-1].title if versions else _("Entwurf")


@admin_only
def overview(request):
    talks = (
        Talk.objects.select_related("owner", "current")
        .prefetch_related("versions", "speakers")
        .order_by("-created_at")
    )
    query = request.GET.get("q", "").strip()[:200]
    entries = [{"talk": talk, "title": _title(talk)} for talk in talks]
    if query:
        # In Python: SQLite ignores case for ASCII letters only.
        needle = query.casefold()

        def text(entry) -> str:
            people = (f"{person.name}\n{person.acct}" for person in entry["talk"].speakers.all())
            return "\n".join((entry["title"], entry["talk"].owner.username, *people)).casefold()

        entries = [entry for entry in entries if needle in text(entry)]
    return render(request, "talks/administration.html", {"entries": entries, "query": query})


@admin_only
def event_list(request):
    public = Q(talks__withdrawn_at__isnull=True, talks__current__isnull=False)
    found = Event.objects.annotate(total=Count("talks"), public=Count("talks", filter=public))
    query = request.GET.get("q", "").strip()[:200]
    needle = query.casefold().removeprefix("#")
    entries = sorted((e for e in found if needle in f"{e.key}\n{e.hashtag.casefold()}"), key=lambda e: e.key)
    return render(request, "talks/administration_events.html", {"entries": entries, "query": query})


@admin_only
def event_manage(request, event_id):
    """Join a double entry with another event, or delete an event."""
    event = get_object_or_404(Event, pk=event_id)
    others = sorted(Event.objects.exclude(pk=event.pk), key=lambda e: e.key)
    if request.method == "POST":
        target = next((e for e in others if str(e.pk) == request.POST.get("target")), None)
        if not request.POST.get("confirm"):
            messages.error(request, _("Bitte bestätige den Schritt."))
        elif "merge" in request.POST and target:
            events.merge(event, target, request.user)
            messages.success(request, _("Zusammengelegt in „%(name)s“.") % {"name": target.name})
            return redirect("administration-events")
        elif "delete" in request.POST:
            events.delete(event)
            messages.success(request, _("„%(title)s“ ist gelöscht.") % {"title": event.name})
            return redirect("administration-events")
        else:  # deleted or merged in the meantime
            messages.error(request, _("Die gewählte Veranstaltung gibt es nicht mehr."))
        return redirect("administration-event", event.pk)
    context = {"event": event, "others": others, "total": event.talks.count()}
    return render(request, "talks/administration_event.html", context)


def delete(request, talk_id):
    talk = get_object_or_404(Talk.objects.select_related("owner", "current"), pk=talk_id)
    if not access.may_delete(request, talk):
        raise Http404
    own = access.is_owner(request, talk)
    title = _title(talk)
    if request.method == "POST":
        if not request.POST.get("confirm"):
            messages.error(request, _("Bitte bestätige das Löschen."))
            return redirect("delete", talk.pk)
        if publishing.delete_talk(talk):
            messages.success(request, _("„%(title)s“ ist gelöscht.") % {"title": title})
        else:
            messages.error(
                request,
                _("Der Vortrag ist gelöscht, aber nicht alle Dateien. Bitte melde das dem Betreiber."),
            )
        return redirect("mine" if own else "administration")
    pictures = SlidePost.objects.filter(slide__version__talk=talk).exclude(url="")
    context = {
        "talk": talk,
        "title": title,
        "own": own,
        "posts": [url for url in [talk.status_url, *pictures.values_list("url", flat=True)] if url],
    }
    return render(request, "talks/delete.html", context)
