from django.utils import timezone

from apps.fedi import tokens


class KeepSignedInMiddleware:
    """Once a day of use, restart the lifetime of the session, its cookie and its token."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.session.get("identity"):
            today = timezone.localdate().isoformat()
            if request.session.get("seen") != today:
                request.session["seen"] = today
                tokens.load(request.session.get("token_key"))
        return self.get_response(request)


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        )
        return response
