from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.fedi import oauth, tokens
from apps.fedi.errors import FediError

from .access import NEEDS, action_token


def safe_next(request, target: str) -> str:
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts=None):
        return target
    return "/meine/"


def begin(request, home, need: str, target: str):
    """Send the browser to the home server for exactly the rights of this task."""
    scopes = list(NEEDS[need])
    stored = tokens.load(request.session.get("token_key") or "")
    if stored and request.session.get("token_base") == home.base:
        scopes += [s for s in stored[1] if s not in scopes and s != "read:accounts"]
    url, pending = oauth.start(home, scopes)
    request.session["pending"] = {"oauth": pending, "need": need, "next": safe_next(request, target)}
    return redirect(url)


def login_view(request):
    need = request.POST.get("need") or request.GET.get("need") or "upload"
    if need not in NEEDS:
        need = "upload"
    target = safe_next(request, request.POST.get("next") or request.GET.get("next") or "")
    account_text = request.POST.get("account", "").strip()
    identity = request.session.get("identity")
    if request.method == "GET" and identity and need == "upload" and request.user.is_authenticated:
        return redirect(target)
    if request.method == "POST":
        try:
            home = oauth.discover(oauth.parse_account(account_text))
            return begin(request, home, need, target)
        except FediError as error:
            messages.error(request, str(error))
    elif identity and not account_text:
        account_text = identity["acct"]
    return render(request, "talks/login.html", {"need": need, "next": target, "account": account_text})


def callback(request):
    pending = request.session.pop("pending", None)
    if not pending or request.GET.get("error"):
        messages.error(request, _("Die Anmeldung wurde abgebrochen. Es wurde nichts gesendet."))
        return redirect(pending["next"] if pending else "/login/")
    try:
        grant = oauth.finish(pending["oauth"], request.GET.get("code", ""), request.GET.get("state", ""))
    except FediError as error:
        messages.error(request, str(error))
        return redirect("/login/")
    identity, need, target = grant.identity, pending["need"], pending["next"]
    previous = request.session.get("identity")
    drafts = request.session.get("drafts", {})
    if previous and previous["acct"] != identity["acct"]:
        drafts = {}  # never carry input over to another account
        tokens.delete(request.session.get("token_key") or "")
        logout(request)
    if need == "upload":
        user, created = get_user_model().objects.get_or_create(username=identity["acct"])
        if created:
            user.set_unusable_password()
            user.save()
        login(request, user)
    request.session["identity"] = identity
    request.session["drafts"] = drafts
    tokens.delete(request.session.pop("token_key", "") or "")
    if any(scope not in ("profile", "read:accounts") for scope in grant.scopes):
        request.session["token_key"] = tokens.store(grant.token, grant.scopes)
        request.session["token_base"] = identity["base"]
    else:  # identity proof only: discard the token right away
        oauth.revoke(identity["base"], grant.token)
    if need not in ("upload", "offer") and not action_token(request, need):
        messages.error(request, _("Der Dienst hat die nötige Berechtigung nicht erteilt."))
    else:
        messages.success(request, _("Verbunden als @%(acct)s. Noch wurde nichts gesendet.") % identity)
    return redirect(target)


@require_POST
def logout_view(request):
    stored = tokens.load(request.session.get("token_key") or "")
    if stored:
        oauth.revoke(request.session.get("token_base", ""), stored[0])
        tokens.delete(request.session["token_key"])
    logout(request)
    return redirect("home")
