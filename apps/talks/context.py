from django.conf import settings


def common(request):
    return {
        "public_origin": settings.PUBLIC_ORIGIN,
        "identity": request.session.get("identity") if hasattr(request, "session") else None,
        "source_url": settings.SOURCE_URL,
        "imprint_url": settings.IMPRINT_URL,
        "privacy_url": settings.PRIVACY_URL,
        "accessibility_url": settings.ACCESSIBILITY_URL,
    }
