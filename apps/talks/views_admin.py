"""Deletion of talks and the administration area, see ADR 0015."""

from functools import wraps

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from . import access, publishing
from .models import SlidePost, Talk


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
        Talk.objects.select_related("owner", "current").prefetch_related("versions").order_by("-created_at")
    )
    query = request.GET.get("q", "").strip()[:200]
    entries = [{"talk": talk, "title": _title(talk)} for talk in talks]
    if query:
        # In Python: SQLite ignores case for ASCII letters only.
        needle = query.casefold()
        entries = [
            entry
            for entry in entries
            if needle in f"{entry['title']}\n{entry['talk'].owner.username}".casefold()
        ]
    return render(request, "talks/administration.html", {"entries": entries, "query": query})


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
