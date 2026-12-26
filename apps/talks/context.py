from django.conf import settings


def common(request):
    return {
        "public_origin": settings.PUBLIC_ORIGIN,
        "identity": request.session.get("identity") if hasattr(request, "session") else None,
    }
