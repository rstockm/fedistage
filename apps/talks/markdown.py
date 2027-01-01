"""A small, safe Markdown renderer for descriptions and slide texts.

Everything is escaped; the only tags in the result are the ones written here. Raw HTML stays
visible text and pictures become links, so nothing is ever loaded from elsewhere. Not supported
on purpose: tables, footnotes, reference links, headings underlined with "---".
Deviations from CommonMark, for people who do not know it: a line break stays a line break,
"Nutzer*innen" is not emphasis, and "1. Juni" and "1. 6. 2022" are dates, not lists.
"""

import re

from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

from . import links

MAX_DEPTH = 8  # quotes and lists inside each other, and emphasis inside emphasis
TOP_HEADING = 3  # the cards around the text have an h2

MONTH = (
    r"(?:Januar|Jänner|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
    r"|Jan\.|Feb\.|Apr\.|Aug\.|Sept?\.|Okt\.|Nov\.|Dez\.)(?!\w)"
)
DATE = rf"(?:{MONTH}|\d{{1,2}}\.(?:\s|\d|$))"  # what follows the day: "Juni", "6. 2022"
ITEM = re.compile(rf" *(?:[-*+]|(?P<number>\d{{1,9}})[.)](?!\s+{DATE}))\s+(?=\S)")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})[^`]*$")
HEADING = re.compile(r" {0,3}(#{1,6})\s+(?=\S)")
RULE = re.compile(r" {0,3}([-*_])(?: *\1){2,} *$")
QUOTE = re.compile(r" {0,3}> ?")

_BODY = r"(?:\\.|[^\\]){1,1000}?"  # bounded, so that unclosed marks cannot make it slow
INLINE = re.compile(
    rf"""
      \\(?P<escaped>[!-/:-@\[-`{{-~\n])
    | (?<!`)(?P<ticks>`+)(?!`)(?P<code>.{{1,1000}}?)(?<!`)(?P=ticks)(?!`)
    | !?\[(?P<label>(?:\\.|[^\\\[\]]){{1,500}})\]
      \(\s*(?P<target>(?i:https?://|mailto:|www\.)[^\s()<>]+(?:\([^\s()<>]*\)[^\s()<>]*)*)
      (?:\s+"[^"]{{0,300}}")?\s*\)
    | <(?P<auto>(?i:https?://)[^\s<>]+)>
    | (?P<url>(?i:{links.URL.pattern}))
    | \*\*(?!\s)(?P<strong>{_BODY})(?<!\s)\*\*(?!\*)
    | (?<!\w)__(?!\s)(?P<strong_>{_BODY})(?<!\s)__(?!\w)
    | (?<![\w*])\*(?![\s*])(?P<em>{_BODY})(?<![\s*])\*(?![\w*])
    | (?<!\w)_(?![\s_])(?P<em_>{_BODY})(?<![\s_])_(?!\w)
    | ~~(?!\s)(?P<del>{_BODY})(?<!\s)~~
    """,
    re.VERBOSE | re.DOTALL,
)


def _plain(text: str) -> str:
    return escape(text).replace("\n", "<br>\n")


def _link(target: str, label: str) -> str:
    """`label` is HTML already."""
    href = target if re.match(r"(?i)https?://|mailto:", target) else f"https://{target}"
    return f'<a href="{escape(href)}" rel="noopener noreferrer">{label}</a>'


def _inline(text: str, depth: int = 0, linked: bool = False) -> str:
    """`linked`: already inside a link, where no other link may start."""
    out, position = [], 0
    while match := INLINE.search(text, position):
        out.append(_plain(text[position : match.start()]))
        position = match.end()
        kind = match.lastgroup
        if kind == "escaped":
            out.append(_plain(match["escaped"]))
        elif kind == "code":
            out.append(f"<code>{escape(match['code'].strip() or match['code'])}</code>")
        elif kind == "target":
            label = _inline(match["label"], depth + 1, linked=True)
            out.append(label if linked else _link(match["target"], label))
        elif kind in ("auto", "url"):
            url = match[kind]
            if kind == "url":
                url = links.trim(url)
                position = match.start() + len(url)
            bare = linked or not links.is_address(url)
            out.append(escape(url) if bare else _link(url, escape(url)))
        else:
            tag = kind.rstrip("_")
            body = match[kind]
            inner = _inline(body, depth + 1, linked) if depth < MAX_DEPTH else _plain(body)
            out.append(f"<{tag}>{inner}</{tag}>")
    out.append(_plain(text[position:]))
    return "".join(out)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _interrupts(line: str, depth: int) -> bool:
    """Whether this line ends the paragraph before it."""
    if FENCE.match(line) or HEADING.match(line) or RULE.match(line):
        return True
    if depth >= MAX_DEPTH:
        return False
    item = ITEM.match(line)
    # A wrapped sentence may well go on with "12. ", so only a list from 1 needs no blank line.
    return bool(QUOTE.match(line) or item and item["number"] in (None, "1"))


def _list(lines: list[str], start: int, depth: int) -> tuple[str, int]:
    first = ITEM.match(lines[start])
    base, ordered = _indent(lines[start]), first["number"] is not None
    items, i = [], start
    while i < len(lines):
        item = ITEM.match(lines[i])
        if not item or RULE.match(lines[i]) or (item["number"] is not None) != ordered:
            break
        content, width = [lines[i][item.end() :]], item.end()
        i += 1
        while i < len(lines):
            line = lines[i]
            if not line:
                after = i
                while after < len(lines) and not lines[after]:
                    after += 1
                if after == len(lines) or _indent(lines[after]) < base + 2:
                    i = after
                    break
                content.append("")
                i = after
            elif _indent(line) >= base + 2:
                content.append(line[min(_indent(line), width) :])
                i += 1
            elif ITEM.match(line) or _interrupts(line, depth):
                break
            else:
                content.append(line.lstrip())
                i += 1
        blocks = _blocks(content, depth + 1)
        if sum(tag == "p" for tag, _ in blocks) == 1:
            blocks = [(tag, html[3:-4] if tag == "p" else html) for tag, html in blocks]
        items.append("<li>" + "\n".join(html for _, html in blocks) + "</li>")
    number = int(first["number"]) if ordered else 1
    opening = ("<ol>" if number == 1 else f'<ol start="{number}">') if ordered else "<ul>"
    return opening + "\n".join(items) + ("</ol>" if ordered else "</ul>"), i


def _blocks(lines: list[str], depth: int = 0) -> list[tuple[str, str]]:
    """Tag and HTML of each block."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line:
            i += 1
        elif fence := FENCE.match(line):
            closing = re.compile(rf" {{0,3}}{re.escape(fence[1])}{fence[1][0]}*$")
            end = i + 1
            while end < len(lines) and not closing.match(lines[end]):
                end += 1
            out.append(("pre", "<pre><code>" + escape("\n".join(lines[i + 1 : end])) + "</code></pre>"))
            i = end + 1
        elif heading := HEADING.match(line):
            tag = f"h{min(len(heading[1]) + TOP_HEADING - 1, 6)}"
            text = line[heading.end() :]
            if (bare := text.rstrip("#")).endswith(" "):
                text = bare.rstrip()
            out.append((tag, f"<{tag}>{_inline(text)}</{tag}>"))
            i += 1
        elif RULE.match(line):
            out.append(("hr", "<hr>"))
            i += 1
        elif depth < MAX_DEPTH and QUOTE.match(line):
            inner = []
            while i < len(lines) and (quote := QUOTE.match(lines[i])):
                inner.append(lines[i][quote.end() :])
                i += 1
            html = "\n".join(html for _, html in _blocks(inner, depth + 1))
            out.append(("blockquote", f"<blockquote>{html}</blockquote>"))
        elif depth < MAX_DEPTH and ITEM.match(line):
            html, i = _list(lines, i, depth)
            out.append(("list", html))
        else:
            end = i + 1
            while end < len(lines) and lines[end] and not _interrupts(lines[end], depth):
                end += 1
            out.append(("p", "<p>" + _inline("\n".join(row.strip() for row in lines[i:end])) + "</p>"))
            i = end
    return out


def render(text: str) -> SafeString:
    lines = [line.expandtabs(4).rstrip() for line in text.replace("\0", "").splitlines()]
    return mark_safe("\n".join(html for _, html in _blocks(lines)))  # noqa: S308 - escaped above
