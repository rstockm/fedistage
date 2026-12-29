"""Prepare a Keynote file so that LibreOffice shows only what the presenter would show.

LibreOffice (libetonyek) ignores "skip slide", draws hidden title and body boxes, repeats
indented slides and cannot resolve Apple's font names. Instead of repairing its output, this
rewrites the object graph of the file before the conversion. LibreOffice also stretches the whole
picture into the frame of a cropped one, so cropped and cut-out images are cut for real with
Pillow. It also renames media files,
because one name with a colon or similar makes LibreOffice refuse the whole document.

Runs in the sandbox as a script, with the standard library and Pillow from SITE_PACKAGES:
    python3 -I -S keynote.py SOURCE.key TARGET.key SITE_PACKAGES
Prints "ok <number of slides>", "old" (unsupported format) or "unclear" (cannot tell which
slides are private). Any other failure means the file is damaged.

A .key file is a zip. Index/*.iwa holds snappy compressed chunks of protobuf objects. Field
numbers are those of the KN and TSWP archives, as documented by the keynote-parser project.
"""

import hashlib
import io
import re
import struct
import sys
import unicodedata
import zipfile

MiB = 1024 * 1024
MAX_INDEX_BYTES = 100 * MiB
MAX_TOTAL_BYTES = 250 * MiB
CHUNK = 64 * 1024

DOCUMENT, SHOW, SLIDE_NODE, SLIDE = 1, 2, 4, 5
CHARACTER_STYLE, PARAGRAPH_STYLE, IMAGE, PACKAGE_METADATA = 2021, 2022, 3005, 11006
MAX_SOURCE_PIXELS = 60_000_000
MAX_SIDE = 2400  # slides are rendered at 1600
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


# --- images ------------------------------------------------------------------------------


class Unsupported(Exception):
    """This picture cannot be cut safely; a grey area takes its place."""


def number(fields, key):
    value = get(fields, key)
    return 0.0 if value is None else struct.unpack("<f", value)[0]


def pair(value):
    """A TSP point or size."""
    if value is None:
        raise Unsupported
    fields = parse(value)
    return number(fields, 1), number(fields, 2)


def message(fields, key):
    value = get(fields, key)
    if value is None:
        raise Unsupported
    return parse(value)


def path_elements(value):
    """(kind, points) of a TSP path: move 1, line 2, quadratic 3, cubic 4, close 5."""
    return [
        (get(element, 1), [pair(point) for n, _, point in element if n == 2])
        for element in (parse(part) for n, _, part in parse(value) if n == 1)
    ]


def outlines(value, scale_x, scale_y):
    """The closed outlines of a cut-out path as polygons in pixels."""
    polygons, points = [], []
    for kind, controls in path_elements(value):
        if kind == 1:
            polygons.append(points)
            points = list(controls)
        elif kind == 2:
            points += controls
        elif kind in (3, 4) and points and len(controls) == kind - 1:
            curve = [points[-1], *controls]
            for step in range(1, 9):
                t, level = step / 8, curve
                while len(level) > 1:
                    level = [
                        (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                        for a, b in zip(level, level[1:], strict=False)
                    ]
                points.append(level[0])
        elif kind != 5:
            raise Unsupported
    polygons.append(points)
    return [[(x * scale_x, y * scale_y) for x, y in polygon] for polygon in polygons if len(polygon) > 2]


def crop_fractions(image, mask):
    """The visible rectangle of a masked image as fractions of its width and height."""
    frame = message(message(image, 1), 1)
    cut = message(message(mask, 1), 1)
    if (get(frame, 3) or 0) & ~3 or number(cut, 4) % 360:  # mirrored, or a rotated mask
        raise Unsupported
    bezier = message(message(mask, 2), 5)
    points = {point for _, controls in path_elements(get(bezier, 3) or b"") for point in controls}
    right = max((x for x, _ in points), default=0)
    bottom = max((y for _, y in points), default=0)
    if points != {(0, 0), (right, 0), (0, bottom), (right, bottom)} or len(points) != 4:
        raise Unsupported  # not a plain rectangle
    width, height = pair(get(frame, 2))
    left, top = pair(get(cut, 1))
    mask_width, mask_height = pair(get(cut, 2))
    if min(width, height, mask_width, mask_height) <= 0:
        raise Unsupported
    return left / width, top / height, (left + mask_width) / width, (top + mask_height) / height


def cut_picture(data, fractions, cutout, natural_size):
    """Apply the cut-out path and the crop. Return (bytes, suffix)."""
    from PIL import Image, ImageChops, ImageDraw, ImageOps

    with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "TIFF", "GIF", "BMP", "WEBP"]) as source:
        if source.width * source.height > MAX_SOURCE_PIXELS:
            raise Unsupported
        picture = ImageOps.exif_transpose(source).convert("RGBA")
    if cutout is not None:
        natural_width, natural_height = pair(natural_size)
        if min(natural_width, natural_height) <= 0:
            raise Unsupported
        visible = Image.new("1", picture.size, 0)
        for polygon in outlines(cutout, picture.width / natural_width, picture.height / natural_height):
            layer = Image.new("1", picture.size, 0)
            ImageDraw.Draw(layer).polygon(polygon, fill=1)
            visible = ImageChops.logical_xor(visible, layer)  # an inner outline is a hole
        alpha = ImageChops.multiply(picture.getchannel("A"), visible.convert("L"))
        picture = Image.composite(picture, Image.new("RGBA", picture.size), alpha)
        picture.putalpha(alpha)
    if fractions is not None:
        width, height = picture.size
        box = [round(value * size) for value, size in zip(fractions, (width, height) * 2, strict=True)]
        if not (-width <= box[0] < box[2] <= 2 * width and -height <= box[1] < box[3] <= 2 * height):
            raise Unsupported
        picture = picture.crop(box)  # outside the picture stays transparent
    picture.thumbnail((MAX_SIDE, MAX_SIDE))
    result = io.BytesIO()
    if picture.getextrema()[3][0] == 255:
        picture.convert("RGB").save(result, "JPEG", quality=90)
        return result.getvalue(), ".jpg"
    picture.save(result, "PNG")
    return result.getvalue(), ".png"


def grey_area():
    from PIL import Image

    result = io.BytesIO()
    Image.new("RGB", (8, 8), (128, 128, 128)).save(result, "PNG")
    return result.getvalue(), ".png"


def data_names(metadata):
    """Data identifier -> the zip entries that may hold it, the preferred one first."""
    names = {}
    for n, _, value in metadata.fields():
        if n == 4:
            entry = parse(value)
            names[get(entry, 1)] = [
                unicodedata.normalize("NFC", "Data/" + name.decode("utf-8", "replace"))
                for name in (get(entry, 4), get(entry, 3))
                if name is not None
            ]
    return names


def cut_images(objects, read):
    """Let every image show only what Keynote shows. Return the new media files.

    LibreOffice takes the unedited original if there is one, and ignores crop and cut-out.
    `read(names)` returns the content of the first existing entry, or None.
    """
    metadata = next((item for item in objects.values() if item.kind == PACKAGE_METADATA), None)
    images = [item for item in objects.values() if item.kind == IMAGE]
    if not images:
        return {}
    if metadata is None:
        raise Unclear
    names = data_names(metadata)
    next_identifier = max(names, default=0) + 1
    files, done, entries = {}, {}, []
    for item in images:
        fields = item.fields()
        shown = get(fields, 15) or get(fields, 11)  # adjusted, else the plain data
        masked = get(fields, 5) is not None
        cutout = get(fields, 10)
        if masked or cutout is not None:
            try:
                mask = objects.get(reference(get(fields, 5)))
                fractions = crop_fractions(fields, mask.fields()) if masked else None
                key = (shown, cutout, fractions, get(fields, 9))
            except Exception:  # a missing or unusual mask hides the whole picture
                fractions, key = None, "grey"
            if key not in done:
                try:
                    content = key != "grey" and shown is not None and read(names.get(reference(shown), []))
                    if not content:
                        raise Unsupported
                    picture, suffix = cut_picture(content, fractions, cutout, get(fields, 9))
                except Exception:  # fail closed: any doubt hides the whole picture
                    picture, suffix = grey_area()
                name = f"cut-{next_identifier}{suffix}"
                files[f"Data/{name}"] = picture
                digest = hashlib.sha1(picture).digest()
                entry = [[1, 0, next_identifier], [2, 2, digest], [3, 2, name.encode()]]
                entries.append([4, 2, serialize([*entry, [4, 2, name.encode()]])])
                done[key] = serialize([[1, 0, next_identifier]])
                next_identifier += 1
            shown = done[key]
        # One source only: no original, thumbnail or unadjusted version that LibreOffice could prefer.
        replaced = without(fields, 10, 11, 12, 13, 15, 16, 17, 23)
        item.replace(replaced + ([[11, 2, shown]] if shown is not None else []))
    if entries:
        metadata.replace(metadata.fields() + entries)
    return files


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
        renamed = plain_names(wanted)
        by_name = {unicodedata.normalize("NFC", name): name for name in wanted}

        def read(names):
            for name in names:
                if name in by_name:
                    return archive.read(entries[by_name[name]])
            return None

        try:
            count = clean(objects)
            media = cut_images(objects, read)
        except Unclear:
            return "unclear"
        for item in objects.values():
            if item.kind == PACKAGE_METADATA and renamed:
                rename_media(item, renamed)
        with zipfile.ZipFile(target, "w") as result:
            for name in wanted:
                if name in files:
                    result.writestr(name, compress(b"".join(item.dump() for item in files[name])))
                else:
                    result.writestr(renamed.get(name, name), archive.read(entries[name]))
            for name, content in media.items():
                result.writestr(name, content)
    return f"ok {count}"


if __name__ == "__main__":
    sys.path.append(sys.argv[3])
    print(prepare(sys.argv[1], sys.argv[2]))
