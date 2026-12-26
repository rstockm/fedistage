#!/usr/bin/env python3
"""Generate the invented demo talk "Licht über dem Hackspace".

All text and drawings are original and written here; no external assets are used.
Needs LibreOffice (soffice). Usage: python3 demo/make_demo.py
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
NAME = "licht-ueber-dem-hackspace"

BACKGROUND = "#0e1220"
PANEL = "#1a2036"
WHITE = "#f2f4fa"
MUTED = "#9aa3bd"
AMBER = "#ffb547"
CYAN = "#4fd1e8"
PINK = "#ff6f9c"
GREEN = "#4ee59a"
VIOLET = "#a78bfa"


class Deck:
    """Collects the automatic styles and pages of a flat ODF presentation."""

    def __init__(self):
        self.graphic_styles: dict[tuple, str] = {}
        self.text_styles: dict[tuple, str] = {}
        self.pages: list[str] = []

    def graphic(self, fill=None, stroke=None, width=0.1, opacity=100):
        key = (fill, stroke, width, opacity)
        return self.graphic_styles.setdefault(key, f"g{len(self.graphic_styles)}")

    def text_style(self, size, color, bold=False, align="start"):
        key = (size, color, bold, align)
        return self.text_styles.setdefault(key, f"t{len(self.text_styles)}")

    # Drawing primitives, all lengths in cm.
    def rect(self, x, y, w, h, fill=None, **style):
        return (
            f'<draw:rect draw:style-name="{self.graphic(fill, **style)}" '
            f'svg:x="{x:.2f}cm" svg:y="{y:.2f}cm" svg:width="{w:.2f}cm" svg:height="{h:.2f}cm"/>'
        )

    def circle(self, cx, cy, r, fill=None, **style):
        return (
            f'<draw:ellipse draw:style-name="{self.graphic(fill, **style)}" svg:x="{cx - r:.2f}cm" '
            f'svg:y="{cy - r:.2f}cm" svg:width="{2 * r:.2f}cm" svg:height="{2 * r:.2f}cm"/>'
        )

    def path(self, points, fill=None, closed=False, curve=False, **style):
        """Polyline, polygon or (curve=True) one cubic Bezier given by four points."""
        x0 = min(x for x, _ in points)
        y0 = min(y for _, y in points)
        w = max(max(x for x, _ in points) - x0, 0.01)
        h = max(max(y for _, y in points) - y0, 0.01)
        local = [f"{round((x - x0) * 1000)} {round((y - y0) * 1000)}" for x, y in points]
        data = f"M {local[0]} " + ("C " if curve else "L ") + " ".join(local[1:])
        if closed:
            data += " Z"
        return (
            f'<draw:path draw:style-name="{self.graphic(fill, **style)}" svg:x="{x0:.3f}cm" '
            f'svg:y="{y0:.3f}cm" svg:width="{w:.3f}cm" svg:height="{h:.3f}cm" '
            f'svg:viewBox="0 0 {round(w * 1000)} {round(h * 1000)}" svg:d="{data}"/>'
        )

    def text(self, x, y, w, h, lines, size, color=WHITE, bold=False, align="start"):
        style = self.text_style(size, color, bold, align)
        body = "".join(f'<text:p text:style-name="{style}">{escape(line)}</text:p>' for line in lines)
        return (
            f'<draw:frame draw:style-name="{self.graphic()}" svg:x="{x}cm" svg:y="{y}cm" '
            f'svg:width="{w}cm" svg:height="{h}cm"><draw:text-box>{body}</draw:text-box></draw:frame>'
        )

    def page(self, shapes, notes=None, hidden=False):
        number = len(self.pages) + 1
        extra = ""
        if notes:
            extra = (
                '<presentation:notes><draw:frame presentation:class="notes" svg:x="2cm" '
                'svg:y="14cm" svg:width="17cm" svg:height="10cm"><draw:text-box>'
                f"<text:p>{escape(notes)}</text:p></draw:text-box></draw:frame></presentation:notes>"
            )
        style = "hidden" if hidden else "page"
        self.pages.append(
            f'<draw:page draw:name="s{number}" draw:style-name="{style}" draw:master-page-name="Dark">'
            f"{''.join(shapes)}{extra}</draw:page>"
        )

    def xml(self):
        styles = []
        for (fill, stroke, width, opacity), name in self.graphic_styles.items():
            props = 'draw:fill="none"'
            if fill:
                props = f'draw:fill="solid" draw:fill-color="{fill}" draw:opacity="{opacity}%"'
            if stroke:
                props += (
                    f' draw:stroke="solid" svg:stroke-color="{stroke}" svg:stroke-width="{width}cm"'
                    f' svg:stroke-opacity="{opacity}%" svg:stroke-linecap="round"'
                )
            else:
                props += ' draw:stroke="none"'
            styles.append(
                f'<style:style style:name="{name}" style:family="graphic">'
                f'<style:graphic-properties {props} draw:auto-grow-height="false"/></style:style>'
            )
        for (size, color, bold, align), name in self.text_styles.items():
            weight = "bold" if bold else "normal"
            styles.append(
                f'<style:style style:name="{name}" style:family="paragraph">'
                f'<style:paragraph-properties fo:text-align="{align}" fo:margin-bottom="0.25cm"/>'
                f'<style:text-properties fo:font-family="Carlito" fo:font-size="{size}pt" '
                f'fo:color="{color}" fo:font-weight="{weight}" fo:hyphenate="false"/></style:style>'
            )
        for name, visibility in (("page", "visible"), ("hidden", "hidden")):
            styles.append(
                f'<style:style style:name="{name}" style:family="drawing-page">'
                f'<style:drawing-page-properties draw:fill="solid" draw:fill-color="{BACKGROUND}" '
                f'presentation:visibility="{visibility}"/></style:style>'
            )
        namespaces = " ".join(
            f'xmlns:{prefix}="urn:oasis:names:tc:opendocument:xmlns:{uri}:1.0"'
            for prefix, uri in (
                ("office", "office"),
                ("style", "style"),
                ("text", "text"),
                ("draw", "drawing"),
                ("presentation", "presentation"),
                ("fo", "xsl-fo-compatible"),
                ("svg", "svg-compatible"),
            )
        )
        return (
            f'<?xml version="1.0" encoding="UTF-8"?>\n<office:document {namespaces} office:version="1.3" '
            'office:mimetype="application/vnd.oasis.opendocument.presentation">'
            f"<office:automatic-styles>{''.join(styles)}"
            '<style:page-layout style:name="wide"><style:page-layout-properties fo:page-width="28cm" '
            'fo:page-height="15.75cm" style:print-orientation="landscape"/></style:page-layout>'
            "</office:automatic-styles><office:master-styles>"
            '<style:master-page style:name="Dark" style:page-layout-name="wide"/></office:master-styles>'
            f"<office:body><office:presentation>{''.join(self.pages)}</office:presentation></office:body>"
            "</office:document>\n"
        )


# Illustrations for the right half of a slide (roughly x 16..26.5, y 3.5..13).


def bulb(deck, x, y, r, color):
    return [
        deck.circle(x, y, r * 1.8, color, opacity=15),
        deck.circle(x, y, r, color),
        deck.rect(x - r * 0.45, y + r * 0.85, r * 0.9, r * 0.7, MUTED),
    ]


def bulbs(deck, color):
    shapes = []
    for x, length, r in ((17.5, 2.2, 0.8), (21.0, 4.6, 1.15), (24.6, 3.0, 0.9)):
        shapes.append(deck.path([(x, 0), (x, 2.5 + length)], stroke=MUTED, width=0.08))
        shapes += bulb(deck, x, 3.3 + length, r, color)
    return shapes


def matrix(deck, color):
    shapes = [deck.rect(16.5, 3.5, 9.6, 9.6, PANEL)]
    for row in range(8):
        for column in range(8):
            lit = abs(row - 3.5) + abs(column - 3.5) <= 3
            shapes.append(deck.circle(17.3 + column * 1.14, 4.3 + row * 1.14, 0.38, color if lit else MUTED,
                                      opacity=100 if lit else 25))  # fmt: skip
    return shapes


def bars(deck, color):
    shapes = [deck.path([(16.3, 12.8), (26.5, 12.8)], stroke=MUTED, width=0.08)]
    for index, height in enumerate((2.1, 3.4, 2.8, 5.2, 6.9, 8.4)):
        shapes.append(deck.rect(16.8 + index * 1.6, 12.7 - height, 1.0, height, color,
                                opacity=45 + index * 11))  # fmt: skip
    return shapes


def pulses(deck, color):
    shapes = []
    for row, duty in enumerate((0.15, 0.5, 0.85)):
        base = 5.6 + row * 3.2
        points = [(16.3, base)]
        for step in range(4):
            x = 16.3 + step * 2.5
            points += [(x, base - 1.7), (x + 2.5 * duty, base - 1.7), (x + 2.5 * duty, base), (x + 2.5, base)]
        shapes.append(deck.path(points, stroke=color, width=0.14))
        shapes.append(deck.text(16.3, base + 0.1, 5, 0.9, [f"{round(duty * 100)} % an"], 13, MUTED))
    return shapes


def rings(deck, color):
    shapes = [
        deck.circle(21.3, 8.2, radius, stroke=ring, width=0.35)
        for radius, ring in ((4.5, VIOLET), (3.5, CYAN), (2.5, GREEN), (1.5, AMBER))
    ]
    return shapes + [deck.circle(21.3, 8.2, 0.55, color)]


def roofs(deck, x0=16.0, x1=27.0, base=13.2):
    heights = (1.8, 2.6, 1.4, 3.0, 2.0, 1.6, 2.4)
    step = (x1 - x0) / len(heights)
    shapes = []
    for index, height in enumerate(heights):
        left, top = x0 + index * step, base - height
        peak = (left + step / 2, top - 0.9)
        outline = [(left, base), (left, top), peak, (left + step, top), (left + step, base)]
        shapes.append(deck.path(
            outline,
            PANEL, closed=True, stroke=MUTED, width=0.04,
        ))  # fmt: skip
        if index % 2 == 0:
            shapes.append(deck.rect(left + step / 2 - 0.2, top + 0.3, 0.4, 0.5, AMBER))
    return shapes


def skyline(deck, color):
    stars = ((17, 4.2), (18.8, 6.0), (20.4, 3.4), (22.9, 5.1), (24.2, 3.9), (26.1, 6.4), (16.6, 7.5))
    moon = deck.circle(24.8, 6.2, 1.1, color)
    return [moon, *(deck.circle(x, y, 0.08, WHITE) for x, y in stars), *roofs(deck)]


def flow(deck, color):
    shapes = [deck.path([(21.25, 4.5), (21.25, 11.9)], stroke=color, width=0.12)]
    for index, label in enumerate(("Sensor", "Mikrocontroller", "Treiber", "Lampe")):
        y = 3.6 + index * 2.5
        shapes.append(deck.rect(17.5, y, 7.5, 1.6, PANEL, stroke=color, width=0.08))
        shapes.append(deck.text(17.5, y + 0.3, 7.5, 1.1, [label], 18, WHITE, align="center"))
    return shapes


def aurora(deck):
    """Slide 17: a green arc above the roofs."""
    stars = ((3, 6), (7.5, 4.6), (13, 4.2), (19, 4.8), (25, 5.8))
    shapes = [deck.circle(x, y, 0.07, WHITE) for x, y in stars]
    for offset, width, opacity in ((0.0, 1.5, 25), (0.1, 0.7, 60), (0.3, 0.2, 100)):
        shapes.append(deck.path(
            [(2.5, 12 + offset), (7, 4.6 + offset), (21, 4.6 + offset), (25.5, 12 + offset)],
            curve=True, stroke=GREEN, width=width, opacity=opacity,
        ))  # fmt: skip
    return shapes + roofs(deck, 1.0, 27.0, 14.2)


def title_art(deck, color):
    """Skyline that also selects the large title layout."""
    return skyline(deck, color)


SLIDES = [
    ("Licht über dem Hackspace", ["Ein Jahr Lampen, Sensoren und dunkle Nächte", "Ein erfundener Vortrag"],
     title_art, AMBER),
    ("Worum es geht", ["Unser Raum unterm Dach war zu dunkel", "und nach dem Umbau viel zu hell",
                       "Dazwischen liegt ein Jahr Basteln"], bulbs, AMBER),
    ("Der Ausgangszustand", ["Zwei Neonröhren, eine davon flackert", "Eine Schreibtischlampe für alle",
                             "Lötplatz nur mit Stirnlampe"], bulbs, CYAN),
    ("Was wir wollten", ["Helles Licht an der Werkbank", "Warmes Licht am Sofa",
                         "Kein Licht, wenn niemand da ist"], matrix, AMBER),
    ("Messen statt raten", ["Ein Helligkeitssensor pro Tisch", "Werte jede Minute gespeichert",
                            "Nach zwei Wochen ein klares Bild"], bars, CYAN),
    ("Die Bauteile", ["LED-Streifen aus der Restekiste", "Aluprofile als Kühlkörper",
                      "Ein kleiner Mikrocontroller"], flow, GREEN),
    ("Dimmen mit Pulsen", ["Die LED ist immer ganz an oder ganz aus",
                           "Das Verhältnis bestimmt die Helligkeit",
                           "Schnell genug, damit nichts flimmert"], pulses, AMBER),
    ("Farbtemperatur", ["Kaltweiß zum Löten", "Warmweiß zum Reden",
                        "Ein Regler mischt beides"], rings, AMBER),
    ("Das erste Netzteil", ["Zu klein gerechnet", "Es pfiff, dann war es still",
                            "Lektion: Reserve einplanen"], bars, PINK),
    ("Sicherheit zuerst", ["Netzspannung nur im geprüften Gehäuse", "Sicherung in jedem Zweig",
                           "Vier Augen vor dem Einschalten"], flow, PINK),
    ("Automatik mit Maß", ["Bewegung schaltet ein", "Ruhe dimmt langsam herunter",
                           "Der Schalter an der Wand gewinnt immer"], flow, CYAN),
    ("Die Matrix an der Wand", ["64 Punkte zeigen den Raumstatus", "Offen, voll oder Bitte leise",
                                "Niemand liest die Anleitung"], matrix, PINK),
    ("Stromverbrauch", ["Jeden Monat ein Blick auf den Zähler", "Die Automatik spart am meisten",
                        "Vergessene Lampen gibt es nicht mehr"], bars, GREEN),
    ("Die Nachbarschaft", ["Unsere Fenster leuchteten die ganze Nacht", "Eine freundliche Beschwerde",
                           "Seitdem schließen um 22 Uhr die Rollos"], skyline, AMBER),
    ("Weniger nach oben", ["Lampen abschirmen", "Nur beleuchten, was man sehen will",
                           "Warm statt blau bei Nacht"], rings, CYAN),
    ("Ein Abend auf dem Dach", ["Alle Lampen aus", "Die Augen brauchen eine Weile",
                                "Dann sieht man erstaunlich viel"], skyline, VIOLET),
    ("Polarlicht", ["Ein grüner Bogen über den Dächern"], None, GREEN),
    ("Was wir gelernt haben", ["Erst messen, dann bauen", "Gutes Licht merkt man nicht",
                               "Dunkelheit ist auch eine Funktion"], bulbs, GREEN),
    ("Zum Nachbauen", ["Fangt mit einem einzigen Tisch an", "Schreibt auf, was ihr verdrahtet",
                       "Fragt Leute, die es schon gemacht haben"], matrix, VIOLET),
    ("Danke!", ["Fragen, Ideen, eigene Lampen?", "Wir sehen uns unterm Dach"], title_art, AMBER),
]  # fmt: skip

CORRECTION = (
    "Korrektur: Die Messwerte",
    ["Ein Sensor hing direkt unter einer Lampe", "Seine Werte waren deutlich zu hoch",
     "Die Folgerungen bleiben gleich"],
    bars,
    PINK,
)  # fmt: skip


def build(slides) -> str:
    deck = Deck()
    for number, (title, lines, art, color) in enumerate(slides, start=1):
        footer = deck.text(20, 14.5, 7, 0.8, [f"{number} / {len(slides)}"], 12, MUTED, align="end")
        if art is None:  # the full width picture slide
            shapes = aurora(deck) + [
                deck.text(2, 0.7, 24, 2.2, [title], 48, color, bold=True, align="center"),
                deck.text(2, 2.7, 24, 1.2, lines, 22, WHITE, align="center"),
            ]
        else:
            large = art is title_art
            shapes = art(deck, color) + [
                deck.rect(1.6, 2.0, 2.4, 0.25, color),
                deck.text(1.5, 2.6, 14, 4.6 if large else 3.6, [title], 44 if large else 34, bold=True),
                deck.text(1.5, 7.8 if large else 6.6, 13.8, 6, lines, 22, MUTED if large else WHITE),
            ]
        deck.page(shapes + [footer])
    return deck.xml()


def convert(source: Path, target_format: str, outdir: Path) -> Path:
    """Convert with a fresh LibreOffice profile. Only for our own, trusted documents."""
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            ["soffice", "--headless", f"-env:UserInstallation={Path(profile).as_uri()}",
             "--convert-to", target_format, "--outdir", str(outdir), str(source)],
            check=True,
            stdout=subprocess.DEVNULL,
            env={**os.environ, "SOURCE_DATE_EPOCH": "1766530800"},
            timeout=300,
        )  # fmt: skip
    return outdir / f"{source.stem}.{target_format}"


def main():
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for stem, slides, formats in (
            (NAME, SLIDES, ("pdf", "pptx", "odp")),
            (f"{NAME}-v2", SLIDES[:16] + [CORRECTION] + SLIDES[16:], ("pdf",)),
        ):
            source = work / f"{stem}.fodp"
            source.write_text(build(slides), encoding="utf-8")
            for target in formats:
                shutil.move(convert(source, target, work), HERE / f"{stem}.{target}")
                print(HERE / f"{stem}.{target}")


if __name__ == "__main__":
    main()
