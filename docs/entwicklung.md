# Entwicklung

## Voraussetzungen

- Python >= 3.13 (über uv verwaltet)
- uv
- LibreOffice Impress
- poppler-utils
- bubblewrap
- util-linux (prlimit)
- gettext (msgfmt)
- Liberation-Schriften

## Befehle

| Befehl | Zweck |
| --- | --- |
| `make setup` | Synchronisiert Abhängigkeiten (`uv sync`), führt Migrationen aus und übersetzt die Locale-Dateien mit `msgfmt`. |
| `make demo` | Führt `setup` aus und legt per `manage.py demo` Demo-Daten an; nutzt kein Netz und verweigert `APP_ENV=production`. |
| `make dev` | Führt `setup` aus und startet Import-Worker und Entwicklungsserver (Strg-C beendet beide). |
| `make smoke` | Spielt die Geschichte im Browser durch (System-Chromium, echter Import, simulierte Fediverse-Server, Port 8765). |
| `make screenshots` | Derselbe Lauf, erneuert `docs/screenshots/`. |
| `make sbom` | Erzeugt `docs/sbom.cdx.json` aus der Python-Umgebung; [Systemkomponenten](sbom-system.md) werden von Hand gepflegt. |
| `make check` | Prüft Formatierung, Lint, Django-Konfiguration, Migrationen und führt die Tests (`pytest`) aus. |

Die App ist danach unter <http://localhost:8000> erreichbar.

## Umgebungsvariablen

| Variable | Vorgabe | Bedeutung |
| --- | --- | --- |
| `APP_ENV` | `development` | `production` aktiviert den Produktionsmodus. |
| `STATE_DIR` | `./var` | Ablage für Datenbank und Dateien (`FILES_DIR` = `STATE_DIR/files`). |
| `ACTION_TOKEN_DIR` | `/tmp/fedistage-tokens-<uid>` | Schreib-Tokens (bis zur Abmeldung), bewusst flüchtig und außerhalb von `STATE_DIR`. |
| `PUBLIC_ORIGIN` | `http://localhost:8000` | Öffentliche Basis-URL; in Produktion zwingend `https`. |
| `DJANGO_SECRET_KEY` | leer | In Produktion erforderlich. |
| `DJANGO_SECRET_KEY_FILE` | nicht gesetzt | Datei mit dem Secret, falls `DJANGO_SECRET_KEY` leer ist. |
| `DEBUG` | `1` | Nur außerhalb von Produktion wirksam; `1` aktiviert Debug. |
| `SANDBOX` | `bwrap` | Isolation des Imports; `landlock` für Hosts ohne User-Namespaces (braucht libseccomp). |
| `COMMENT_COUNT_CACHE_SECONDS` | `60` | Wie lange Likes und Boosts je Kommentar zwischengespeichert werden. |
| `SOURCE_URL` | GitHub-Repo | Link „Quelltext“ im Seitenfuß. Wer eine veränderte Fassung betreibt, trägt hier deren Quelltext ein (AGPL §13). |
| `IMPRINT_URL`, `PRIVACY_URL`, `ACCESSIBILITY_URL` | leer | Seiten des Betreibers für Impressum, Datenschutz und Barrierefreiheit. Ohne Wert erscheint kein Link. |
| `FEDI_ALLOW_LOOPBACK` | nicht gesetzt | `1` erlaubt Loopback-Testserver, nie in Produktion. |

## Hinweise

- Ohne `bubblewrap` werden Importe abgelehnt.
- `make demo` benötigt kein Netz und verweigert `APP_ENV=production`.
