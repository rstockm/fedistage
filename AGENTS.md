# FediStage

- KISS: kleinster Weg zum echten Vortrag und echten Gespräch. Django-Templates, eigenes CSS, Vanilla-JS; kein HTMX/Tailwind/Node.
- Oberfläche: `docs/styleguide.md` ist verbindlich; Werte nur über die Variablen in `static/app.css`.
- Dokumentation Deutsch. Entscheidungen in `docs/adr/`, Verhalten in `openspec/changes/`. Schnittstellen: `docs/schnittstellen.md`.
- Prüfen: `make check`; bei Abläufen oder UI zusätzlich `make smoke`, README-Text nachziehen.
- Tests nutzen `tests/fakemasto.py`. Echte Server (`scripts/live-check.py`) nur mit Auftrag; Testbeiträge wieder löschen, Tokens nie ausgeben.
- `40C3/`, `docs/ux/index.html` und die alten Bilder in `docs/ux/` sind historisch und bleiben unverändert.
- Keine Veröffentlichung, kein Push oder Deployment ohne Auftrag. Eigener Code steht unter AGPL-3.0-or-later.

## Parallel arbeiten (verbindlich für Menschen und Agenten)

Viele arbeiten gleichzeitig, jede Person in eigenem Klon. Details: `CONTRIBUTING.md`.

- Eine Aufgabe (Issue), ein Branch, ein kleiner Pull Request. Nichts außerhalb der Aufgabe ändern: kein Nebenbei-Refactoring, kein Umformatieren, kein Umsortieren.
- Vor Beginn und vor dem Pull Request `main` holen und den Branch darauf aktualisieren. Fremde Änderungen nie verwerfen, kein Force-Push auf fremde Branches.
- `models.py` und Migrationen nur, wenn die Aufgabe das Label `migration` trägt (höchstens eine gleichzeitig offen).
- `static/app.css` und `django.po`: nur die betroffenen Zeilen. `msgmerge` nicht über die ganze Datei laufen lassen.
- Nicht in Pull Requests erneuern: `docs/screenshots/`, `docs/sbom*`. Das macht die Projektleitung auf `main`. Bei sichtbaren Änderungen einen Screenshot an den Pull Request hängen.
- Neue Abhängigkeiten nur nach Absprache im Issue.
- Größere Verhaltensänderungen: eigener Change unter `openspec/changes/<name>/`, nicht den MVP-Change erweitern.
