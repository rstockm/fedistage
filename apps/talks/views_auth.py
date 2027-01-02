from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.fedi import oauth, profile_code, tokens
from apps.fedi.errors import FediError

from .access import IDENTITY, NEEDS, action_token


def safe_next(request, target: str) -> str:
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts=None):
        return target
    return "/meine/"


def begin(request, home, need: str, target: str):
    """Send the browser to the home server for exactly the rights of this task.

    If only the identity is needed and the service has no OAuth for us, continue with the profile code.
    """
    scopes = list(NEEDS[need])
    stored = tokens.load(request.session.get("token_key") or "")
    if stored and request.session.get("token_base") == home.base:
        scopes += [s for s in stored[1] if s in oauth.ALL_SCOPES and s not in (*scopes, "read:accounts")]
    try:
        url, pending = oauth.start(home, scopes)
    except oauth.NoOAuth:
        if need not in IDENTITY:
            raise
        return begin_code(request, home, need, target)
    request.session["pending"] = {"oauth": pending, "need": need, "next": safe_next(request, target)}
    return redirect(url)


class CodeUnavailable(FediError):
    """The profile code cannot be used for this account, so it must not be offered again."""


def begin_code(request, home, need: str, target: str):
    """Continue with a code for the public profile. A code still valid for this account stays."""
    proof = request.session.get("profile_code", {}).get("proof")
    if not proof or proof["actor_url"] != home.actor_url or not profile_code.usable(proof):
        try:
            proof = profile_code.start(home)
        except FediError as error:
            raise CodeUnavailable(error.message, status=error.status) from None
    request.session["profile_code"] = {"proof": proof, "need": need, "next": safe_next(request, target)}
    return redirect("profile-code")


def login_view(request):
    need = request.POST.get("need") or request.GET.get("need") or "upload"
    if need not in NEEDS:
        need = "upload"
    target = safe_next(request, request.POST.get("next") or request.GET.get("next") or "")
    account_text = request.POST.get("account", "").strip()
    identity = request.session.get("identity")
    if request.method == "GET" and identity and need == "upload" and request.user.is_authenticated:
        return redirect(target)
    fallback = request.session.pop("code_offer", None) if need in IDENTITY else None
    if request.method == "POST":
        home, fallback = None, None
        by_code = need in IDENTITY and request.POST.get("way") == "code"
        try:
            home = oauth.discover(oauth.parse_account(account_text))
            return (begin_code if by_code else begin)(request, home, need, target)
        except FediError as error:
            messages.error(request, str(error))
            if home and need in IDENTITY and not isinstance(error, CodeUnavailable):
                fallback = home.acct
    elif fallback:
        account_text = fallback
    elif identity and not account_text:
        account_text = identity["acct"]
    context = {"need": need, "next": target, "account": account_text, "fallback": fallback}
    return render(request, "talks/login.html", context)


def _failed(request, pending: dict):
    """Back to the sign-in page, which offers the profile code if the identity is all we need."""
    if pending["need"] in IDENTITY:
        request.session["code_offer"] = pending["oauth"]["acct"]
    return redirect(reverse("login") + "?" + urlencode({"need": pending["need"], "next": pending["next"]}))


def callback(request):
    pending = request.session.pop("pending", None)
    if not pending or request.GET.get("error"):
        messages.error(request, _("Die Anmeldung wurde abgebrochen. Es wurde nichts gesendet."))
        if pending and pending["need"] in IDENTITY:
            return _failed(request, pending)
        return redirect(pending["next"] if pending else "/login/")
    try:
        grant = oauth.finish(pending["oauth"], request.GET.get("code", ""), request.GET.get("state", ""))
    except FediError as error:
        messages.error(request, str(error))
        return _failed(request, pending)
    identity, need = grant.identity, pending["need"]
    _sign_in(request, identity, need)
    tokens.revoke(request.session.pop("token_key", None), keep=grant.token)
    if any(scope not in ("profile", "read:accounts", "read") for scope in grant.scopes):
        request.session["token_key"] = tokens.store(grant.token, grant.scopes, identity["base"])
        request.session["token_base"] = identity["base"]
    else:  # identity proof only: discard the token right away
        oauth.revoke(identity["base"], grant.token)
    if need not in IDENTITY and not action_token(request, need):
        messages.error(request, _("Der Dienst hat die nötige Berechtigung nicht erteilt."))
    return redirect(pending["next"])


def profile_code_view(request):
    """Show the code and look for it in the profile on request."""
    pending = request.session.get("profile_code")
    if not pending:
        return redirect("login")
    proof = pending["proof"]
    if not profile_code.usable(proof):
        del request.session["profile_code"]
        messages.error(request, _("Der Code ist abgelaufen. Bitte beginne erneut."))
        return redirect(
            reverse("login") + "?" + urlencode({"need": pending["need"], "next": pending["next"]})
        )
    if request.method == "POST":
        proof["checks"] += 1
        request.session.modified = True
        try:
            identity = profile_code.check(proof)
        except FediError as error:
            messages.error(request, str(error))
            return redirect("profile-code")
        del request.session["profile_code"]
        _sign_in(request, identity, pending["need"])
        messages.success(
            request,
            _("Verbunden als @%(acct)s. Du kannst den Code jetzt aus deinem Profil entfernen.") % identity,
        )
        return redirect(pending["next"])
    return render(request, "talks/profile_code.html", pending)


def _sign_in(request, identity: dict, need: str) -> None:
    """Bind the confirmed identity to the session, whichever way it was confirmed."""
    previous = request.session.get("identity")
    drafts = request.session.get("drafts", {})
    if previous and previous["acct"] != identity["acct"]:
        drafts = {}  # never carry input over to another account
        tokens.revoke(request.session.get("token_key"))
        logout(request)
    if need == "upload":
        user, created = get_user_model().objects.get_or_create(username=identity["acct"])
        if created:
            user.set_unusable_password()
            user.save()
        name = identity.get("name", "")[:150]
        if user.first_name != name:  # shown where the service does not tell visitors, see interactions.py
            user.first_name = name
            user.save(update_fields=["first_name"])
        login(request, user)
    request.session["identity"] = identity
    request.session["drafts"] = drafts


@require_POST
def logout_view(request):
    tokens.revoke(request.session.get("token_key"))
    logout(request)
    return redirect("home")
