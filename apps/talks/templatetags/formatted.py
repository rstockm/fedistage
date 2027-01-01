"""`{{ talk.description|markdown }}` and `{{ slide.text|slide_text }}`."""

from django import template

from apps.talks import slidetext
from apps.talks.markdown import render

register = template.Library()


@register.filter
def markdown(text: str):
    return render(text)


@register.filter
def slide_text(text: str):
    return render(slidetext.to_markdown(text))
