"""The rewrite of Keynote objects, without LibreOffice."""

import zipfile

import pytest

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
