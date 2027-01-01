"""Links written on the slides, read from their reading texts."""

import re

from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString

# With a scheme, with "www.", or a bare domain followed by a path. A domain alone ("Node.js") is
# too often just a word. The lookbehind leaves out mail addresses and Fediverse handles.
URL = re.compile(
    r"(?<![\w@./-])(?:https?://|www\.|(?:[\w-]+\.)+[^\W\d_]{2,}/)[^\s<>\"“”„‘«»|]*", re.IGNORECASE
)
OPEN = ("/", "_", "=", "&", "?", "%", "#")  # an address rarely ends like this
# Symbols in static/icons/links.svg, for the sites the talks link to most; all else is "web".
# Matched against the host name, so nothing is ever asked of the linked sites.
ICONS = (
    ("youtube", r"(.+\.)?youtube\.com|youtu\.be"),
    ("github", r"(.+\.)?github\.(com|io)"),
    ("codeberg", r"(.+\.)?codeberg\.(org|page)"),
    ("wikipedia", r"(.+\.)?wikipedia\.org"),
    # There is no list of Mastodon servers here: the usual host names.
    ("mastodon", r"(.+\.)?(mastodon|social)\..+|.+\.social"),
    ("peertube", r"spectra\.video|(.+\.)?peertube\..+"),
    ("vimeo", r"(.+\.)?vimeo\.com"),
    ("x", r"(.+\.)?(x|twitter)\.com"),
    ("flickr", r"(.+\.)?flickr\.com"),
    ("slideshare", r"(.+\.)?slideshare\.net"),
)


def _continues(line: str, following: str) -> bool:
    """Whether the address at the end of `line` goes on in the next line of the slide."""
    words, head = line.split(), following.split()
    if not words or not head or not URL.search(words[-1]):
        return False
    last, head = words[-1], head[0].rstrip(".,;:!")
    # A lone sign or a number is rather a bullet or the page number.
    if len(head) < 2 or head.isdigit() or URL.match(head):
        return False
    if head.startswith(("/", "?", "&")):
        return True
    if last.endswith("-"):
        return head[0].isalnum()
    # After "/" or "=" an ordinary word may as well follow: only join what looks like an address.
    return last.endswith(OPEN) and re.search(r"[\w%][/_=&?#-]|\.\w\w|\d", head) is not None


def _trim(url: str) -> str:
    """Without the punctuation of the sentence around it; paired brackets belong to the address."""
    pairs = {")": "(", "]": "[", "}": "{"}
    while url and url[-1] in ".,;:!?'’…)]}":
        if url[-1] in pairs and url.count(pairs[url[-1]]) >= url.count(url[-1]):
            break
        url = url[:-1]
    return url


def find(text: str) -> list[str]:
    """All addresses in the order they appear, repeats included, broken lines rejoined."""
    lines: list[str] = []
    for line in text.splitlines():
        if lines and _continues(lines[-1], line):
            lines[-1] = lines[-1].rstrip() + line.lstrip()
        else:
            lines.append(line)
    found = (_trim(match.group()) for line in lines for match in URL.finditer(line))
    # A scheme or "www." with nothing behind it is not an address.
    return [url for url in found if not re.fullmatch(r"(?i)(https?:/{0,2}|www)", url)]


def _label(url: str) -> SafeString:
    """The address without its scheme, the host marked, breaking after a slash or before a parameter."""
    short = re.sub(r"(?i)^https?://", "", url).rstrip("/")
    host = re.match(r"[^/?#]*", short).group()
    first, *parts = re.split(r"(?<=/)(?!/)|(?=[?&#])", short)
    tail = format_html_join("", SafeString("<wbr>{}"), ((part,) for part in parts))
    return format_html("<b>{}</b>{}{}", host, first[len(host) :], tail)


def _icon(url: str) -> str:
    """The symbol of the linked site."""
    host = re.split(r"[/?#]", url.split("//", 1)[1], maxsplit=1)[0]
    host = host.rsplit("@", 1)[-1].split(":")[0].rstrip(".").removeprefix("www.").lower()
    return next((name for name, pattern in ICONS if re.fullmatch(pattern, host)), "web")


def items(texts: list[str]) -> list[tuple[str, SafeString, str]]:
    """Target, label and symbol of every link in these reading texts."""
    found = []
    for text in texts:
        for url in find(text):
            href = url if re.match(r"(?i)https?://", url) else f"https://{url}"
            found.append((href, _label(url), _icon(href)))
    return found
