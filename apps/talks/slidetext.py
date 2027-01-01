"""Turn the text that `pdftotext` read from a slide into Markdown.

The plain text has lost the layout: bullets are single characters, sometimes on a line of their
own, and every wrapped line ends in a line break. This puts back what can be told from the text
alone. In doubt the text stays as it is: a missed list is harmless, an invented one is not.
No word is ever dropped, only bullets without text and unprintable symbols are.
"""

import math
import re
import unicodedata
from dataclasses import dataclass, field

from . import links
from .markdown import DATE

BULLETS = "•◦‣⁃∙▪▫■□●○◆◇❖▸▹►▻▶➢➤"
# Also ordinary characters ("o", "§", "Ø" and "ü" are what is left of symbol fonts).
WEAK_BULLETS = "-–—*·o§Øü"
LIGATURES = str.maketrans({chr(0xFB00 + i): s for i, s in enumerate(["ff", "fi", "fl", "ffi", "ffl"])})
NUMBER = re.compile(rf"(\d{{1,2}})[.)](?:\s+(?!{DATE})(.*)|$)")
# "Produktions- und": here the hyphen stands for a missing word.
ELLIPSIS = re.compile(r"(?:und|oder|bzw\.?|sowie|bis|and|or)\b")
# No line of its own ends with one of these, so the next line goes on with the sentence:
# small words, and adjectives before their noun ("das einzelne", "diesem").
UNFINISHED = re.compile(
    r"der|den|das|des|The|ein|einer|einen|und|oder|von|vom|zu|zum|zur|im|in|an|am|auf|aus|bei|für|mit|nach|über|unter|als"
    r"|wie|ist|sind|(?:k|m|d|s)ein(?:en|er)?|(?:unser|ihr|dies|jed)e[nr]|[a-zäöüß]{2,}(?:e|em|es)"
    r"|a|of|and|or|to|for|with|from|by|on|at|is"
)
WRAPPED = 40  # characters; shorter lines are rather labels than running text
MAX_HEADING = 100
MAX_LEVELS = 4  # a slide with a hundred kinds of bullets must not indent a hundred levels


@dataclass
class Row:
    """A line, later a list item or a paragraph. `key` tells the kinds of bullets apart."""

    text: str
    key: str = ""
    number: int = 0
    lines: list[str] = field(default_factory=list)


def _symbol(char: str) -> bool:
    """A glyph of a symbol font, which has no meaning in any other font."""
    return unicodedata.category(char) == "Co"


def _marker(line: str) -> Row:
    """Split a bullet or number from its text. Whether weak ones count is decided later."""
    first, rest = line[0], line[1:]
    if (first in BULLETS or _symbol(first)) and not (rest and (rest[0] in BULLETS or _symbol(rest[0]))):
        return Row(rest.strip(), first)
    if first in WEAK_BULLETS and rest[:1].isspace():
        return Row(rest.strip(), first)
    if number := NUMBER.match(line):
        return Row((number[2] or "").strip(), "1", int(number[1]))
    return Row(line)


def _rows(text: str) -> list[Row]:
    """All lines with their accepted markers; an empty row is a blank line."""
    source = links.rejoin(text.translate(LIGATURES).splitlines())
    source = [" ".join(line.split()) for line in source]
    rows = [_marker(line) if line else Row("") for line in source]
    filled = [i for i, row in enumerate(rows) if source[i]]
    numbers = [i for i in filled if rows[i].number]
    refused = set()

    previous = 0
    for place, i in enumerate(numbers):
        number = rows[i].number
        following = rows[numbers[place + 1]].number if place + 1 < len(numbers) else 0
        # "2. Schritt" as the title is no list, nor is a single "3. Platz" somewhere.
        alone = number == 1 and i != filled[0]
        if following == number + 1 or alone or previous and previous == number - 1:
            previous = number
        else:
            refused.add(i)

    counts: dict[str, int] = {}
    for i in filled:
        counts[rows[i].key] = counts.get(rows[i].key, 0) + 1
    before = Row("")
    for i in filled:
        row = rows[i]
        if row.key and row.key in WEAK_BULLETS:
            # "§ 5", "Ø 12 km", and "o" as a word
            word = row.key in "§Ø" and row.text[:1].isdigit() or row.key == "o" and row.text[:1].islower()
            below = before.key and i not in refused and row.key in "-–" and not row.text[:1].islower()
            if word or not (counts[row.key] > 1 or below):
                refused.add(i)
        if i in refused:
            rows[i] = Row(source[i])
        before = rows[i]

    for row in rows:
        row.text = " ".join("".join(" " if _symbol(c) else c for c in row.text).split())
    return rows


def _usual_width(lines: list[str]) -> int:
    """Length of a full line. Ignores the longest of many: a rejoined word makes it too long."""
    lengths = sorted(map(len, lines))
    return lengths[math.ceil(0.75 * len(lengths)) - 1] if len(lengths) > 4 else max(lengths, default=0)


def _overfull(line: str, following: str, width: float) -> bool:
    """Whether the next word had no room left in this line: then the break is only a wrap."""
    return len(line) + 1 + len(following.split()[0]) > width


def _is_address(text: str) -> bool:
    return " " not in text and bool(links.find(text))


def _glue(line: str, following: str, width: int, item: bool = False, prose: bool = False) -> str:
    """What belongs between two lines: a space, nothing (after a hyphen) or the line break."""
    words = line.split()
    if _is_address(following) or _is_address(words[-1]):
        return "\n"
    if re.search(r"[^\W\d_]-$", line) and following[0].isalpha():
        return " " if ELLIPSIS.match(following) else ""
    if (len(words) == 1 or following[0] in "§→✓✔✗✘") and not item:
        return "\n"  # labels, or words one below the other
    if line[-1] == ",":
        return " "
    if line[-1] in ".!?:;…" and not item and not prose:
        return "\n"
    if not following[0].isupper() and not following[0].isdigit():
        same = line[-1].islower() and following[0].islower()
        return " " if same or _overfull(line, following, 0.85 * width) else "\n"
    if prose:
        return " " if _overfull(line, following, 0.85 * width) else "\n"
    if not item and not UNFINISHED.fullmatch(words[-1]) and not (line.isupper() and following.isupper()):
        # "Projekte managen", "Dokumente erstellen": only a long line is likely to be wrapped.
        if len(line) < WRAPPED or not words[-1].islower():
            return "\n"
    elif not item:
        return " "
    return " " if _overfull(line, following, width) else "\n"


def _unwrap(lines: list[str]) -> list[str]:
    """Undo the wrapping within one block of lines."""
    width = _usual_width(lines)
    pairs = list(zip(lines, lines[1:], strict=False))
    full = sum(_overfull(line, following, width) for line, following in pairs)
    prose = len(pairs) >= 3 and width >= WRAPPED and full >= 0.75 * len(pairs)
    out = lines[:1]
    for line, following in pairs:
        glue = _glue(line, following, width, prose=prose)
        if glue == "\n":
            out.append(following)
        else:
            out[-1] += glue + following
    return out


def _attach(rows: list[Row]) -> list[Row]:
    """Give bullets that stand on lines of their own the text that follows them."""
    out, i = [], 0
    while i < len(rows):
        if not rows[i].key or rows[i].text:
            out.append(rows[i])
            i += 1
            continue
        run = [rows[i]]
        while i + len(run) < len(rows) and rows[i + len(run)].key and not rows[i + len(run)].text:
            run.append(rows[i + len(run)])
        i += len(run)
        # The lines behind the bullets, over blank ones as long as there are too few.
        end, texts = i, []
        while end < len(rows) and not rows[end].key and (rows[end].text or len(texts) < len(run)):
            if rows[end].text:
                texts.append(rows[end].text)
                if len(run) == 1:
                    break  # more lines follow as with any other item
            end += 1
        if len(run) == 1:
            if texts:
                # Set apart from its text, a bullet has a wide indent: another level than "• text".
                key = run[0].key if run[0].number else run[0].key + " "
                out.append(Row(texts[0], key, run[0].number))
                i = end + 1
            elif run[0].number:
                out.append(Row(f"{run[0].number}."))
            continue
        if len(texts) > len(run):
            texts = _unwrap(texts)
        if len(texts) == len(run):
            out += [Row(text, row.key, row.number) for row, text in zip(run, texts, strict=True)]
            i = end
        else:  # cannot tell which belongs to which; numbers are kept as text
            out += [Row(f"{row.number}.") for row in run if row.number]
            out.append(Row(""))
    return out


def _escape(line: str) -> str:
    """Nothing on a slide is meant as Markdown. Addresses stay as they are, they become links."""
    out, position = [], 0
    for start, url in links.locate(line):
        out.append(re.sub(r"([\\`*_\[<~])", r"\\\1", line[position:start]))
        out.append(url)
        position = start + len(url)
    out.append(re.sub(r"([\\`*_\[<~])", r"\\\1", line[position:]))
    line = "".join(out)
    line = re.sub(r"^(\d{1,9})([.)])(?=\s|$)", r"\1\\\2", line)
    return re.sub(r"^(?=#{1,6}(?:\s|$)|>|[-+](?:\s|$)|---)", r"\\", line)


def _blocks(rows: list[Row]) -> list[Row]:
    """Rows joined to list items and paragraphs, each with its unwrapped `lines`."""
    items = [i for i, row in enumerate(rows) if row.key]
    listed = []
    for i in items:
        listed.append(rows[i].text)
        while (i := i + 1) < len(rows) and rows[i].text and not rows[i].key:
            listed.append(rows[i].text)
    width = _usual_width(listed)

    blocks: list[Row] = []
    current: Row | None = None
    last = ""  # the line before, as it stood on the slide
    for row in rows:
        if not row.text:
            current = None
        elif row.key:
            current = Row("", row.key, row.number, [row.text])
            blocks.append(current)
        elif current and current.key:
            glue = _glue(last, row.text, width, item=True)
            if glue != "\n":
                current.lines[-1] += glue + row.text
            elif (last[-1] in ".!?" or _is_address(last)) and not _is_address(row.text):
                current = Row("", lines=[row.text])  # complete, so this is the text below the list
                blocks.append(current)
            else:
                current.lines.append(row.text)
        elif current:
            current.lines.append(row.text)
        else:
            current = Row("", lines=[row.text])
            blocks.append(current)
        last = row.text
    for block in blocks:
        if not block.key:
            block.lines = _unwrap(block.lines)
    return blocks


def _has_heading(blocks: list[Row]) -> bool:
    """Whether the first line is the title of the slide, not a sentence or a label in a drawing."""
    if not blocks or blocks[0].key:
        return False
    title, *rest = blocks[0].lines
    others = [line for block in blocks[1:] for line in block.lines] + rest
    words = len(title.split())
    below = (rest or blocks[1].lines)[0] if others else ""
    return (
        bool(others)
        and len(title) <= MAX_HEADING
        and sum(char.isalpha() for char in title) > 1
        and title[0] not in "„“”\"«»‚'(…"
        and title[-1] not in ",;"
        and not (title[-1] == "." and words > 8)
        and not links.find(title)
        and (words > 1 or any(b.key for b in blocks) or len(below.split()) > 4)
    )


def to_markdown(text: str) -> str:
    blocks = _blocks(_attach(_rows(text)))
    parts: list[str] = []
    if _has_heading(blocks):
        title = _escape(blocks[0].lines.pop(0))
        parts.append("# " + re.sub(r"#$", r"\\#", title))
    levels: list[tuple[str, int]] = []  # key and indent of the open lists
    for block in blocks:
        if not block.lines:
            continue
        lines = [_escape(line) for line in block.lines]
        if not block.key:
            levels = []
            parts.append("\n".join(lines))
            continue
        keys = [key for key, _ in levels]
        inline = block.key.rstrip()
        if block.key in keys:
            del levels[keys.index(block.key) + 1 :]
        elif block.key != inline and inline in keys:
            # Bullets set apart are the outer level, even if an inner one came first.
            del levels[keys.index(inline) + 1 :]
            levels[-1] = (block.key, levels[-1][1])
        elif len(levels) == MAX_LEVELS:
            levels[-1] = (block.key, levels[-1][1])
        else:
            levels.append((block.key, levels[-1][1] + (4 if levels[-1][0] == "1" else 2) if levels else 0))
        indent = levels[-1][1]
        marker = f"{block.number}." if block.number else "-"
        item = " " * indent + marker.ljust(3 if block.number else 1) + " "
        item += ("\n" + " " * (indent + (4 if block.number else 2))).join(lines)
        if len(keys) and parts:
            parts[-1] += "\n" + item
        else:
            parts.append(item)
    return "\n\n".join(parts)
