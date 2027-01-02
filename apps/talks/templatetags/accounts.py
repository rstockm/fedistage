"""`{% account acct %}`: a Fediverse account as a link that opens the account panel (static/app.js)."""

from django import template
from django.urls import reverse
from django.utils.html import format_html

from apps.talks import interactions

register = template.Library()


@register.simple_tag
def account(acct: str, name: str = "", url: str = "", talks: bool = True):
    """`name` and `url` win over what was collected; without `talks` the account gave none here."""
    known = interactions.person(acct)
    user, _sep, domain = acct.partition("@")
    url = url or known.get("url") or f"https://{domain}/@{user}"
    page = reverse("profile", args=[acct]) if talks else ""
    return format_html(
        '<a class="owner-link" href="{}" data-person="@{}" data-known="{}" '
        'data-url="{}" data-talks="{}">@{}</a>',
        page or url,
        acct,
        name or known.get("name", ""),
        url,
        page,
        acct,
    )
