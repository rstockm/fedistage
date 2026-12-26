# Theme-Entwurf „Graphit“

Mockup mit erfundenen Daten. Mit Korn und Bernstein in die App übernommen; verbindlich ist der [Styleguide](../../styleguide.md). Stand 26. Dezember 2026.

```sh
python3 build.py                                   # Seiten neu erzeugen
python3 -m http.server 8777 --bind 127.0.0.1       # dann http://localhost:8777/player.html
```

## Prinzip

| Ebene | Farbe | Verwendung |
|---|---|---|
| versenkt | `#08080a` | Kopfleiste, Bühne der Folie, Eingabefelder, Bildbeitrag |
| Grund | `#17181b` | Seitenhintergrund mit feiner Struktur |
| angehoben | `#202125` | Karten, mit heller Oberkante |
| Bedienung | `#2a2b30` / `#ececee` | Knöpfe; die Hauptaktion ist hell |

Ein einziger Akzent, sparsam. Die Struktur liegt nur auf dem Hintergrund. „Korn“ ist eine eigene SVG-Datei und passt damit zur bestehenden CSP (`img-src 'self'`).

## Gegenüber der App neu (braucht kleine Template-Änderungen)

Gemeinsame schwarze Bühne für Folie und Blättern, Fortschrittslinie, Initialen im Gespräch, ruhigere Metazeile.

## Orientierung

Recherche durch zwei Subagenten, die Werte sind nicht einzeln an den Quellen nachgeprüft und dienten nur als Richtung:
[Radix Colors](https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale), [Vercel Geist](https://vercel.com/geist/colors), [Material 3](https://m3.material.io/styles/color/roles), [Elevation im Dark Mode](https://seangeng.com/writing/dark-mode-elevation).
