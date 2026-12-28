from django.conf import settings

from . import avatar


def common(request):
    identity = request.session.get("identity") if hasattr(request, "session") else None
    return {
        "public_origin": settings.PUBLIC_ORIGIN,
        "identity": identity,
        "initials": avatar.initials(identity) if identity else "",
        "avatar_version": avatar.version(identity) if identity and identity.get("avatar") else "",
        "source_url": settings.SOURCE_URL,
        "imprint_url": settings.IMPRINT_URL,
        "privacy_url": settings.PRIVACY_URL,
        "accessibility_url": settings.ACCESSIBILITY_URL,
    }
