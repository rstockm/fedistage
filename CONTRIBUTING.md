# Mitmachen auf dem 40C3

In fünf Schritten vom Klon zum Pull Request. Welchen Editor oder Agenten (Harness) du nutzt, ist egal.

**English:** follow the five steps below; you can paste the setup prompt in step 2 into your coding agent. Code and commit subjects are English, docs are German. Contributions are AGPL-3.0-or-later.

**Du brauchst:** GitHub-Konto, eigenen Agenten mit eigenem API-Key, Linux mit `git`, `make` und [`uv`](https://docs.astral.sh/uv/). Der Dokumentimport läuft nur unter Linux; auf macOS oder Windows nimm eine Linux-VM (WSL2 ist ungetestet). Ohne Setup: Projektleitung fragen, oder Textprobe und Telefontest auf <https://fedistage.wolkenbar.de> übernehmen.

## 1. Forken und klonen

Auf GitHub [forken](https://github.com/rstockm/fedistage/fork), dann (nicht unter `/tmp`, sonst schlägt ein Sandbox-Test fehl):

```sh
git clone https://github.com/<dein-name>/fedistage.git && cd fedistage
git remote add upstream https://github.com/rstockm/fedistage.git
```

## 2. Einrichten

Systempakete:

```sh
# Debian/Ubuntu
sudo apt-get install libreoffice-impress poppler-utils bubblewrap util-linux gettext fonts-liberation fonts-crosextra-carlito
# Fedora
sudo dnf install libreoffice-impress poppler-utils bubblewrap util-linux gettext liberation-fonts google-carlito-fonts
```

Ubuntu ab 24.04 sperrt die Sandbox; bis zum Neustart öffnet sie `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`.

Dann selbst `make demo && make dev` (<http://localhost:8000>) oder deinen Agenten im Projektordner damit starten:

```text
Richte dieses Projekt für mich ein.
1. Lies AGENTS.md, CONTRIBUTING.md und openspec/config.yaml. Diese Regeln gelten für alles Weitere.
2. Prüfe die Voraussetzungen aus docs/entwicklung.md. Installationen und sudo nur nach Rückfrage.
3. Installiere OpenSpec nach https://raw.githubusercontent.com/Fission-AI/OpenSpec/main/install.md
   und richte es für diesen Harness ein. Das Projekt ist schon initialisiert: openspec/ nicht neu
   anlegen. Danach muss `git status` sauber sein.
4. Führe `make demo` und `make check` aus.
5. Fasse in höchstens zehn Zeilen zusammen: Stand, offene Aufgaben, was nicht funktioniert.
```

## 3. OpenSpec nutzen

[OpenSpec](https://openspec.dev/docs) hält fest, *was* gebaut wird, bevor Code entsteht. Ohne Prompt aus Schritt 2:

```sh
curl -fsSL https://openspec.dev/cli/install.sh | sh   # oder: npm install -g @fission-ai/openspec (Node >= 22.20)
openspec init --tools <dein-harness> --scope global   # z. B. claude, opencode, codex, cursor
openspec list                                         # offene Changes
```

Danach den Harness neu starten. Die Telemetrie schaltet `export OPENSPEC_TELEMETRY=0` ab.

- **Lesen:** `openspec/changes/add-fedistage-mvp/` mit `proposal.md`, `design.md`, `tasks.md` und `specs/`.
- **Fehler, Texte, kleine Korrekturen:** kein Change nötig.
- **Größere Verhaltensänderung:** eigener Change mit `/openspec-propose <name>` (Codex: `$openspec-propose`), Vorschlag im Issue abstimmen, dann `/openspec-apply-change`. Den MVP-Change nicht erweitern, `openspec/specs/` erst beim Archivieren fortschreiben.

## 4. Aufgabe nehmen

Die [Issues mit Label `40C3`](https://github.com/rstockm/fedistage/issues?q=is%3Aopen+label%3A40C3) sind die Aufgabenliste; `good first issue` eignet sich zum Einstieg. Eine Person je Issue, vor dem Start kommentieren oder zuweisen lassen. Zu zweit ist gern gesehen.

## 5. Bauen und abgeben

```sh
git fetch upstream && git switch -c thema/kurzbeschreibung upstream/main
# arbeiten
make check       # immer
make smoke       # zusätzlich bei Abläufen oder UI (braucht Chromium)
git fetch upstream && git merge upstream/main
git push -u origin HEAD
```

Pull Request öffnen und Vorlage ausfüllen. Die CI muss grün sein, die Projektleitung führt zusammen. Ein Merge löst kein Deployment aus.

## Entwicklungsregeln

Verbindlich für Menschen und Agenten ([AGENTS.md](AGENTS.md)):

- **KISS:** Django-Templates, eigenes CSS, Vanilla-JS. Kein HTMX, Tailwind oder Node in der App.
- **Ein Issue, ein Branch, ein kleiner Pull Request.** Kein Nebenbei-Refactoring, kein Umformatieren. Fremde Änderungen nie verwerfen, kein Force-Push auf fremde Branches.
- **Sprache:** Doku auf Deutsch, Code und Commit-Betreff auf Englisch.
- **Oberfläche:** [Styleguide](docs/styleguide.md), Werte nur über die Variablen in `static/app.css`.
- **Tests** laufen gegen `tests/fakemasto.py`. Echte Anmeldung nur mit Einwilligung und Testkonto, Testbeiträge wieder löschen.
- **Keine** Secrets, Tokens, privaten Vorträge, Profile, Standortdaten oder Screenshots aus echten Sitzungen. Sicherheitsprobleme privat melden ([SECURITY.md](SECURITY.md)).
- **Neue Abhängigkeiten** nur nach Absprache im Issue. Neue Laufzeitdienste sowie Sicherheits-, Daten- oder Betriebsentscheidungen als ADR in `docs/adr/` vorschlagen.
- **Lizenz:** Dein Beitrag steht unter AGPL-3.0-or-later; du versicherst, dass du das darfst, auch für vom Agenten erzeugten Code.

Hier kracht es sonst:

| Datei | Regel |
| --- | --- |
| `models.py`, Migrationen | Nur mit Label `migration`, höchstens eines gleichzeitig offen. |
| `static/app.css`, `django.po` | Nur betroffene Zeilen; kein `msgmerge` über die ganze Datei. |
| `docs/screenshots/`, `docs/sbom*` | Nicht anfassen, erneuert die Projektleitung. Screenshot an den Pull Request hängen. |
| `40C3/`, `docs/ux/index.html`, alte Bilder in `docs/ux/` | Historisch, bleiben unverändert. |

Für zweite Arbeitskopien auf demselben Rechner `git worktree` nutzen. `make dev` (Port 8000) und `make smoke` (Port 8765) haben feste Ports und laufen nicht doppelt.

## Nachschlagen

[Befehle und Variablen](docs/entwicklung.md) · [Schnittstellen](docs/schnittstellen.md) · [Projektplan](docs/projektplan.md) · [Nutzerwege](docs/ux/fediverse.md) · [Linux-Betrieb](docs/linux.md)

**Screenshots (Projektleitung):** `make screenshots` erzeugt sie auf `main` aus dem Demobestand, Desktop 1.440 × 900 und mobil 390 × 844; Bedienbarkeit auch bei 320 CSS-Pixeln prüfen. Abgedeckt sind Suche, Folie, Profil, Anmeldung, private Vorschau, Veröffentlichung, Gespräch und Materialangebot. Mit Alternativtext relativ verlinken, Lücken benennen, keine gestalteten Ersatzbilder.
