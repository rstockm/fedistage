"""Prepare a Keynote file so that LibreOffice shows only what the presenter would show.

LibreOffice (libetonyek) ignores "skip slide", draws hidden title and body boxes, repeats
indented slides and cannot resolve Apple's font names. Instead of repairing its output, this
rewrites the object graph of the file before the conversion. It also renames media files,
because one name with a colon or similar makes LibreOffice refuse the whole document.

Runs in the sandbox as a script, standard library only:
    python3 -I -S keynote.py SOURCE.key TARGET.key
Prints "ok <number of slides>", "old" (unsupported format) or "unclear" (cannot tell which
slides are private). Any other failure means the file is damaged.

A .key file is a zip. Index/*.iwa holds snappy compressed chunks of protobuf objects. Field
numbers are those of the KN and TSWP archives, as documented by the keynote-parser project.
"""

import re
import sys
import unicodedata
import zipfile

MiB = 1024 * 1024
MAX_INDEX_BYTES = 100 * MiB
MAX_TOTAL_BYTES = 250 * MiB
CHUNK = 64 * 1024

DOCUMENT, SHOW, SLIDE_NODE, SLIDE = 1, 2, 4, 5
CHARACTER_STYLE, PARAGRAPH_STYLE, PACKAGE_METADATA = 2021, 2022, 11006
PLAIN_NAME = re.compile(r"Data/[A-Za-z0-9 ._()-]+")


class Unclear(Exception):
    pass


# --- snappy and protobuf -----------------------------------------------------------------


def read_varint(data, position):
    result = shift = 0
    while True:
        byte = data[position]
        position += 1
        result |= (byte & 127) << shift
        if byte < 128:
            return result, position
        shift += 7
        if shift > 63:
            raise ValueError("varint")


def varint(number):
    out = bytearray()
    while number > 127:
        out.append(number & 127 | 128)
        number >>= 7
    out.append(number)
    return bytes(out)


def unsnap(block):
    expected, position = read_varint(block, 0)
    if expected > 4 * MiB:
        raise ValueError("chunk")
    out = bytearray()
    while position < len(block):
        tag = block[position]
        position += 1
        kind = tag & 3
        if kind == 0:
            length = tag >> 2
            if length >= 60:
                width = length - 59
                length = int.from_bytes(block[position : position + width], "little")
                position += width
            out += block[position : position + length + 1]
            position += length + 1
        else:
            if kind == 1:
                length = ((tag >> 2) & 7) + 4
                offset = ((tag >> 5) << 8) | block[position]
                position += 1
            else:
                width = 2 if kind == 2 else 4
                length = (tag >> 2) + 1
                offset = int.from_bytes(block[position : position + width], "little")
                position += width
            if not 0 < offset <= len(out):
                raise ValueError("offset")
            for _ in range(length):
                out.append(out[-offset])
        if len(out) > expected:
            raise ValueError("chunk")
    if len(out) != expected:
        raise ValueError("chunk")
    return bytes(out)


def decompress(data):
    out = bytearray()
    position = 0
    while position < len(data):
        length = int.from_bytes(data[position + 1 : position + 4], "little")
        out += unsnap(data[position + 4 : position + 4 + length])
        position += 4 + length
        if len(out) > MAX_INDEX_BYTES:
            raise ValueError("index too large")
    return bytes(out)


def compress(data):
    """Valid snappy without compression: one literal per chunk."""
    out = bytearray()
    for start in range(0, len(data), CHUNK):
        part = data[start : start + CHUNK]
        block = varint(len(part)) + bytes([61 << 2]) + (len(part) - 1).to_bytes(2, "little") + part
        out += b"\x00" + len(block).to_bytes(3, "little") + block
    return bytes(out)


def parse(message):
    """A message as a list of [number, wire type, value]; order is kept."""
    fields = []
    position = 0
    while position < len(message):
        key, position = read_varint(message, position)
        number, wire = key >> 3, key & 7
        if wire == 0:
            value, position = read_varint(message, position)
        else:
            if wire == 2:
                length, position = read_varint(message, position)
            elif wire in (1, 5):
                length = 8 if wire == 1 else 4
            else:
                raise ValueError("wire type")
            value = message[position : position + length]
            if len(value) != length:
                raise ValueError("truncated")
            position += length
        fields.append([number, wire, value])
    return fields


def serialize(fields):
    out = bytearray()
    for number, wire, value in fields:
        out += varint(number << 3 | wire)
        if wire == 0:
            out += varint(value)
        else:
            if wire == 2:
                out += varint(len(value))
            out += value
    return bytes(out)


def get(fields, number):
    return next((value for n, _, value in fields if n == number), None)


def reference(value):
    return None if value is None else get(parse(value), 1)


def references(fields, number):
    return [reference(value) for n, _, value in fields if n == number]


def without(fields, *numbers):
    return [field for field in fields if field[0] not in numbers]


# --- objects -----------------------------------------------------------------------------


class Archive:
    """One object of an .iwa file: its header and message payloads."""

    def __init__(self, header, payloads):
        self.header = header
        self.payloads = payloads
        self.identifier = get(header, 1)
        self.kind = get(parse(get(header, 2)), 1) if payloads else None

    def fields(self):
        return parse(self.payloads[0])

    def replace(self, fields):
        self.payloads[0] = serialize(fields)
        info = next(field for field in self.header if field[0] == 2)
        parts = parse(info[2])
        for part in parts:
            if part[0] == 3:
                part[2] = len(self.payloads[0])
        info[2] = serialize(parts)

    def dump(self):
        header = serialize(self.header)
        return varint(len(header)) + header + b"".join(self.payloads)


def archives(data):
    position = 0
    while position < len(data):
        length, position = read_varint(data, position)
        header = parse(data[position : position + length])
        position += length
        payloads = []
        for number, _, info in header:
            if number == 2:
                size = get(parse(info), 3)
                payloads.append(data[position : position + size])
                if len(payloads[-1]) != size:
                    raise ValueError("truncated")
                position += size
        yield Archive(header, payloads)


def font(name):
    """An installed family for a font name; Apple's names are unknown to LibreOffice."""
    if name.startswith(("Liberation", "Carlito", "Caladea", "DejaVu", "Noto")):
        return name
    if name.startswith("Calibri"):
        return "Carlito"
    if name.startswith(("Courier", "Menlo", "Monaco", "SFMono", "Andale")):
        return "Liberation Mono"
    if name.startswith(("Times", "Georgia", "Palatino", "Baskerville", "Garamond", "Cambria")):
        return "Liberation Serif"
    return "Liberation Sans"


def replace_font(archive):
    fields = archive.fields()
    for field in fields:
        if field[0] == 11 and field[1] == 2:
            properties = parse(field[2])
            names = [part for part in properties if part[0] == 5 and part[1] == 2]
            if not names:
                continue
            for part in names:
                part[2] = font(part[2].decode("utf-8", "replace")).encode()
            field[2] = serialize(properties)
            archive.replace(fields)


def presented_nodes(objects, tree):
    """Slide nodes in the order of the presentation, each once, skipped ones left out."""
    start = references(tree, 2) or [reference(get(tree, 1))]
    stack = start[::-1]
    seen, shown = set(), []
    while stack:
        identifier = stack.pop()
        if identifier in seen:
            continue
        seen.add(identifier)
        node = objects.get(identifier)
        if node is None or node.kind != SLIDE_NODE:
            raise Unclear
        fields = node.fields()
        if get(fields, 2) is not None:  # the old root node has no slide
            skipped = get(fields, 4)
            if skipped is None:
                raise Unclear
            if not skipped:
                shown.append(identifier)
        stack.extend(references(fields, 1)[::-1])
    return shown


def clean(objects):
    """Change the objects in place and return the number of slides that are presented."""
    document = objects.get(1)
    if document is None or document.kind != DOCUMENT:
        raise Unclear
    show = objects.get(reference(get(document.fields(), 2)))
    if show is None or show.kind != SHOW:
        raise Unclear
    fields = show.fields()
    tree = next((field for field in fields if field[0] == 3), None)
    if tree is None:
        raise Unclear
    shown = presented_nodes(objects, parse(tree[2]))
    # A flat list: libetonyek shows nested nodes a second time.
    tree[2] = serialize([[2, 2, serialize([[1, 0, identifier]])] for identifier in shown])
    show.replace(fields)
    for identifier in shown:
        node = objects[identifier]
        node_fields = node.fields()
        node.replace(without(node_fields, 1))
        slide = objects.get(reference(get(node_fields, 2)))
        if slide is None or slide.kind != SLIDE:
            raise Unclear
        parts = slide.fields()
        drawn = set(references(parts, 7))
        # A title or body box that is switched off is not among the drawables of the slide.
        hidden = [number for number in (5, 6) if reference(get(parts, number)) not in drawn]
        slide.replace(without(parts, 27, *hidden))  # 27: presenter notes
    for archive in objects.values():
        if archive.kind in (CHARACTER_STYLE, PARAGRAPH_STYLE):
            replace_font(archive)
    return len(shown)


def entry_name(info):
    """The name as Keynote wrote it: zipfile reads unflagged UTF-8 names as code page 437."""
    if info.flag_bits & 0x800:
        return info.filename
    return info.filename.encode("cp437").decode("utf-8", "replace")


def plain_names(names):
    """New names for media files that LibreOffice cannot open."""
    renamed = {}
    for number, name in enumerate(names):
        if name.startswith("Data/") and not PLAIN_NAME.fullmatch(name):
            suffix = re.search(r"\.[A-Za-z0-9]{1,5}$", name)
            renamed[name] = f"Data/media-{number}{suffix.group() if suffix else ''}"
    return renamed


def rename_media(archive, renamed):
    """Point the package metadata to the new names (field 4 of each data entry)."""
    normalized = {unicodedata.normalize("NFC", old): new for old, new in renamed.items()}
    fields = archive.fields()
    for field in fields:
        if field[0] != 4 or field[1] != 2:
            continue
        data = parse(field[2])
        for number in (4, 3):  # the file name, else the preferred name
            value = get(data, number)
            old = value is not None and "Data/" + value.decode("utf-8", "replace")
            new = old and normalized.get(unicodedata.normalize("NFC", old))
            if new:
                data = [*without(data, 4), [4, 2, new.removeprefix("Data/").encode()]]
                field[2] = serialize(data)
                break
    archive.replace(fields)


# --- file --------------------------------------------------------------------------------


def prepare(source, target):
    with zipfile.ZipFile(source) as archive:
        entries = {entry_name(info): info for info in archive.infolist() if not info.is_dir()}
        if "Index/Document.iwa" not in entries:
            return "old"
        wanted = [name for name in entries if name.startswith(("Data/", "Index/", "Metadata/"))]
        if sum(entries[name].file_size for name in wanted) > MAX_TOTAL_BYTES:
            raise ValueError("too large")
        files, objects, total = {}, {}, 0
        for name in wanted:
            if name.startswith("Index/") and name.endswith(".iwa"):
                data = decompress(archive.read(entries[name]))
                total += len(data)
                if total > MAX_INDEX_BYTES:
                    raise ValueError("index too large")
                files[name] = list(archives(data))
                objects.update((item.identifier, item) for item in files[name])
        try:
            count = clean(objects)
        except Unclear:
            return "unclear"
        renamed = plain_names(wanted)
        for item in objects.values():
            if item.kind == PACKAGE_METADATA and renamed:
                rename_media(item, renamed)
        with zipfile.ZipFile(target, "w") as result:
            for name in wanted:
                if name in files:
                    result.writestr(name, compress(b"".join(item.dump() for item in files[name])))
                else:
                    result.writestr(renamed.get(name, name), archive.read(entries[name]))
    return f"ok {count}"


if __name__ == "__main__":
    print(prepare(sys.argv[1], sys.argv[2]))
