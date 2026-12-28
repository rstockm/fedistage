# Inventar: Systemkomponenten und Assets

Ergänzt [`sbom.cdx.json`](sbom.cdx.json) (Python-Pakete aus der Entwicklungsumgebung, erzeugt mit `make sbom`). Stand 24. Dezember 2026, Entwicklungsrechner Fedora 44 (aarch64). Für die ausgerollte Instanz stehen alle Debian- und Python-Pakete samt Version in [`sbom-image.txt`](sbom-image.txt) (Basis `python:3.13-slim`, per Digest im `Dockerfile`; zusätzlich `uv` 0.8.22 zum Bau). Die Lizenztexte der Debian-Pakete liegen im Image unter `/usr/share/doc/*/copyright`; eine Auswertung je Paket steht aus. Statt bubblewrap nutzt die Instanz libseccomp2 (LGPL-2.1). Die Tabelle unten beschreibt den Entwicklungsrechner.

## Laufzeit

Python-Pakete zur Laufzeit: Django (BSD-3-Clause), asgiref (BSD-3-Clause), sqlparse (BSD), Gunicorn (MIT), Pillow (MIT-CMU), WhiteNoise (MIT). Übrige Einträge der SBOM sind Entwicklungs- und Prüfwerkzeuge.

| Systemkomponente | Version | Lizenz laut Paket (gekürzt) |
|---|---|---|
| Python | 3.14.11 | Python-2.0.1 |
| SQLite | 3.51.2 | gemeinfrei (blessing) |
| LibreOffice Impress | 26.2.7.3 | MPL-2.0, LGPL-3.0 und weitere |
| Poppler-Werkzeuge | 26.01.0 | GPL-2.0 oder GPL-3.0 und weitere |
| bubblewrap | 0.12.0 | LGPL-2.1-or-later |
| util-linux (`prlimit`) | 2.41.6 | GPL-2.0 und weitere |
| gettext (nur Build) | 0.26 | GPL-3.0-or-later und weitere |
| Liberation-Schriften | 2.1.5 | OFL-1.1-RFN |
| Carlito | 1.103 | OFL-1.1 |
| Chromium (nur Browsertest) | 159.0 | BSD-3-Clause und weitere |

Die Programme werden als eigene Prozesse aufgerufen und nicht mit ausgeliefert.

## Mitgelieferte Assets

- `static/` (CSS, JavaScript, Favicon, Korn-Textur): im Projekt erstellt, kein Fremdcode.
- `static/fonts/`: Inter Tight (latin, latin-ext, variabel, woff2), Copyright The Inter Project Authors, OFL-1.1; Lizenztext in [`OFL.txt`](../static/fonts/OFL.txt) wird mit ausgeliefert. Übernommen aus Fediwings.
- `demo/`: erfundener Vortrag, mit `demo/make_demo.py` erzeugt. Die PDFs betten Carlito und Liberation Serif ein (OFL-1.1, Einbettung erlaubt).
- `40C3/`: Pitchmaterial mit eigener Stückliste, derzeit nicht Teil des Repositories.

## Offen

- Eigener Code: AGPL-3.0-or-later ([LICENSE](../LICENSE)). Die Laufzeitpakete (BSD, MIT, MIT-CMU) und die OFL-Schriften sind damit vereinbar.
- Der Seitenfuß verlinkt den Quelltext. Wer eine veränderte Fassung betreibt, muss dort nach AGPL §13 den eigenen anbieten (`SOURCE_URL`).
- Wird ein Container-Image gebaut und weitergegeben, sind Quell- und Hinweispflichten der GPL-/LGPL-Komponenten zu erfüllen.
