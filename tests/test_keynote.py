"""The rewrite of Keynote objects, without LibreOffice."""

import io
import struct
import zipfile

import pytest
from PIL import Image

from apps.talks import keynote


def field(number, value):
    if isinstance(value, int):
        return [number, 0, value]
    return [number, 2, value]


def ref(identifier):
    return keynote.serialize([field(1, identifier)])


def message(*fields):
    return keynote.serialize(list(fields))


def item(identifier, kind, *fields):
    payload = message(*fields)
    info = message(field(1, kind), field(3, len(payload)))
    return keynote.Archive([field(1, identifier), field(2, info)], [payload])


def deck(*nodes, skipped_known=True):
    """Slides 1..n as (skipped, title shown); slide 1 is nested below the first node too."""
    objects = [item(1, keynote.DOCUMENT, field(2, ref(2)))]
    refs = []
    for number, (skipped, title_shown) in enumerate(nodes):
        node, slide, title = 10 + number, 100 + number, 1000 + number
        children = [field(1, ref(11))] if number == 0 and len(nodes) > 1 else []
        flag = [field(4, int(skipped))] if skipped_known else []
        objects.append(item(node, keynote.SLIDE_NODE, *children, field(2, ref(slide)), *flag))
        drawn = [field(7, ref(title))] if title_shown else []
        objects.append(item(slide, keynote.SLIDE, field(5, ref(title)), *drawn, field(27, ref(9))))
        refs.append(field(2, ref(node)))
    objects.append(item(2, keynote.SHOW, field(3, message(*refs))))
    return {entry.identifier: entry for entry in objects}


def test_presented_slides_once_without_skipped_hidden_and_notes():
    objects = deck((False, True), (False, False), (True, True))
    assert keynote.clean(objects) == 2
    tree = keynote.parse(keynote.get(objects[2].fields(), 3))
    assert keynote.references(tree, 2) == [10, 11]
    assert keynote.get(objects[10].fields(), 1) is None  # no nested repetition
    assert keynote.get(objects[100].fields(), 5) is not None
    assert keynote.get(objects[101].fields(), 5) is None  # switched-off title
    assert keynote.get(objects[100].fields(), 27) is None  # notes


def test_unknown_skip_state_is_refused():
    with pytest.raises(keynote.Unclear):
        keynote.clean(deck((False, True), skipped_known=False))


def test_compression_round_trip_keeps_changed_lengths():
    objects = deck((False, False))
    keynote.clean(objects)
    data = b"".join(entry.dump() for entry in objects.values()) * 500
    assert keynote.decompress(keynote.compress(data)) == data
    assert len(list(keynote.archives(data))) == len(objects) * 500


@pytest.mark.parametrize(
    "name, family",
    [
        ("HelveticaNeue-Light", "Liberation Sans"),
        ("Calibri-Bold", "Carlito"),
        ("Menlo-Regular", "Liberation Mono"),
        ("TimesNewRomanPSMT", "Liberation Serif"),
        ("NotoSans-Regular", "NotoSans-Regular"),
    ],
)
def test_fonts(name, family):
    assert keynote.font(name) == family


def test_media_names():
    names = ["Data/ok-1 (2).png", "Data/Bild: eins-2.png", "Data/Über-3.jpg", "Index/Document.iwa"]
    assert keynote.plain_names(names) == {names[1]: "Data/media-1.png", names[2]: "Data/media-2.jpg"}


def test_old_format(tmp_path):
    with zipfile.ZipFile(tmp_path / "old.key", "w") as archive:
        archive.writestr("index.apxl", "<presentation/>")
    assert keynote.prepare(tmp_path / "old.key", tmp_path / "out.key") == "old"
    assert not (tmp_path / "out.key").exists()


def floats(x, y):
    return message([1, 5, struct.pack("<f", x)], [2, 5, struct.pack("<f", y)])


def rectangle(width, height):
    corners = [(1, (0, 0)), (2, (width, 0)), (2, (width, height)), (2, (0, height))]
    elements = [field(1, message(field(1, kind), field(2, floats(*point)))) for kind, point in corners]
    return message(*elements, field(1, message(field(1, 5))))


def picture(red_right_of=50):
    image = Image.new("RGB", (100, 100), (0, 0, 255))
    image.paste((255, 0, 0), (0, 0, red_right_of, 100))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def image_objects(mask_angle=0.0, flags=3, cutout=None):
    """A 200 x 200 frame whose right half is visible: the red left half is cropped away."""
    geometry = [field(1, floats(0, 0)), field(2, floats(200, 200)), field(3, flags)]
    cut = [field(1, floats(100, 0)), field(2, floats(100, 200)), [4, 5, struct.pack("<f", mask_angle)]]
    bezier = message(field(3, rectangle(10, 20)))
    fields = [field(1, message(field(1, message(*geometry)))), field(5, ref(51)), field(11, ref(7))]
    fields += [field(13, ref(7)), field(9, floats(100, 100))]
    if cutout:
        fields.append(field(10, cutout))
    mask = (field(1, message(field(1, message(*cut)))), field(2, message(field(5, bezier))))
    data = message(field(1, 7), field(3, b"photo.png"), field(4, b"photo.png"))
    objects = [item(50, keynote.IMAGE, *fields), item(51, 3006, *mask)]
    objects.append(item(2, keynote.PACKAGE_METADATA, field(4, data)))
    return {entry.identifier: entry for entry in objects}


def cut_result(objects):
    media = keynote.cut_images(objects, lambda names: picture() if "Data/photo.png" in names else None)
    fields = objects[50].fields()
    assert keynote.get(fields, 13) is None and keynote.reference(keynote.get(fields, 11)) == 8
    (content,) = media.values()
    return Image.open(io.BytesIO(content)).convert("RGBA")


def test_cropped_part_is_gone():
    result = cut_result(image_objects())
    assert result.size == (50, 100)
    assert all(b > 200 and r < 60 for _, (r, _, b, _) in result.getcolors(5000))


def test_cut_out_path_becomes_transparent():
    result = cut_result(image_objects(cutout=rectangle(100, 40)))
    assert result.getpixel((25, 20))[3] == 255 and result.getpixel((25, 70))[3] == 0


@pytest.mark.parametrize("change", [{"mask_angle": 30.0}, {"flags": 7}])
def test_uncertain_crop_hides_the_picture(change):
    result = cut_result(image_objects(**change))
    assert result.getcolors() == [(64, (128, 128, 128, 255))]


def test_missing_mask_hides_the_picture():
    objects = image_objects()
    del objects[51]
    assert cut_result(objects).getcolors() == [(64, (128, 128, 128, 255))]


def test_same_crop_is_stored_once():
    objects = image_objects()
    fields = objects[50].fields()
    objects[52] = item(52, keynote.IMAGE, *[list(part) for part in fields])
    assert len(keynote.cut_images(objects, lambda names: picture())) == 1
