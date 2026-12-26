# Betrieb aus einem GitHub-Release

**Für den späteren öffentlichen Pilot.** Diese Anleitung für erfahrene Server-Admins beschreibt den Sollzustand. Die MVP-App läuft lokal ([Entwicklung](entwicklung.md)), ein freigegebenes Release gibt es noch nicht.

> **Im MVP noch nicht vorhanden:** `check_import`, `cleanup`, `set_moderator`, `TRUSTED_PROXIES`, `SITE_NAME`, `DEFAULT_LANGUAGE`, Kontakt-, Datenschutz- und Regelseiten, Moderation, `deploy/`, Cloudron-Baudateien, CI. Abgelaufene Tokens räumt die App beim nächsten Speichern selbst weg. Vor einem öffentlichen Betrieb sind diese Punkte zu klären. Für die [MVP-Vorführung](projektplan.md) genügen der lokale Start und freigegebene Testgegenstellen.

Der Quellstand ist für alle Betreiber gleich. Dieses Dokument beschreibt, was eine beliebige Umgebung bereitstellen muss. Die beiden ersten Anleitungen zeigen die Zuordnung zu [Linux mit systemd und nginx](linux.md) und [Cloudron mit CLI](cloudron.md). Wer einen anderen Prozessmanager nutzt, kann dieselben Kommandos, Einstellungen und Prüffälle übernehmen.

## 1. Was GitHub liefert

| Bestandteil eines veröffentlichten Tags | Was er reproduzierbar macht |
|---|---|
| Python-Projekt, Templates, Übersetzungen, Frontendquellen, Schema- und Datenmigrationen | Gleicher Funktionsumfang vom ersten Start bis zum Update. |
| `pyproject.toml`, `uv.lock`, fixierte Tool-Versionen, Systempaketliste, `Makefile` | Gemeinsame Prüfungen und Build mit öffentlichen Bezugsquellen. |
| `.env.example`, Konfigurationsreferenz, Beispielkonfigurationen in `deploy/`, Cloudron-Baudateien | Keine privaten Vorlagen, geheimen Projektpakete oder manuell gepatchten Quellen. |
| Tests, Generator für synthetische Vorträge, GitHub Actions, Inventargenerator, Lizenzen und NOTICE | Gleiche Abnahme und prüfbare Weitergabe. |
| README, Betriebsanleitungen, Changelog, OpenSpec und ADRs | Installation, Aktualisierung, Migration, Sicherung und Rückfall. |

`main` ist der Entwicklungsstand. Ein Release trägt einen unveränderlichen SemVer-Tag `vX.Y.Z`. Es nennt Commit-ID, minimale Ausgangsversion und Zwischenupdates, Versionen der getesteten Werkzeuge, neue Konfigurationswerte, Auswirkungen auf Daten, Ausfallzeit, Rückfallweg und bekannte Grenzen. Sicherheitskorrekturen werden hier ebenfalls veröffentlicht. Betreiber wählen den Zeitpunkt. Kein automatischer Abruf von ausführbarem Code durch die laufende App.

### Quelle auswählen und prüfen

`REPO_URL`, `TAG` und `RELEASE_COMMIT` stehen künftig in README bzw. Release. Vorprüfung in einem eigenen Arbeitsbereich ohne Produktionszugänge. Bei einem Fehler anhalten.

```sh
git clone "$REPO_URL" fedistage
cd fedistage
git fetch origin --tags
git switch --detach "$TAG"
test "$(git rev-parse HEAD)" = "$RELEASE_COMMIT"
test -z "$(git status --porcelain)"
make check
test -z "$(git status --porcelain)"
git worktree add --detach "../source-$TAG" "$RELEASE_COMMIT"
```

Beim Update im ursprünglichen Klon ab `git fetch` mit neuem Tag und Commit wiederholen. Den frischen Arbeitsbaum `source-$TAG` als Quelle verwenden. Keine lokalen Einstellungen in den Quellbaum schreiben. Forks können das gemeinsame Repo als `upstream` verfolgen. Für normalen Betrieb genügt ein Klon.

## 2. Gemeinsames Anwendungspaket

- Python 3.13, `uv`, SQLite mit FTS5, aktuelle unterstützte Linux-Laufzeit mit isolierbaren Unterprozessen. Node wird nicht benötigt. Die Versionsdateien des jeweiligen Releases legen Patchstände fest.
- Gemeinsame Build-Schritte: `uv sync --frozen --no-dev`, `msgfmt` für `locale/`, `.venv/bin/python manage.py collectstatic --noinput`. Nur statische Anwendungsassets kommen in den Auslieferungspfad. Der Build braucht keine Produktionsschlüssel oder Verbindung zur operativen Datenbank.
- Systemprogramme: `sqlite3`, LibreOffice Impress im Headless-Betrieb, Poppler-Werkzeuge, bubblewrap und `prlimit` (mit User-Namespaces), gettext, Fontconfig und dokumentierte freie Schriften. Der Import-Selbsttest prüft Zugriffsbeschränkungen, Ressourcenlimits und Schriften. Ohne bestandenen Isolationstest bleibt der betroffene Parser aus.
- Das gebaute Programm bleibt im Betrieb schreibgeschützt. Web und Import verwenden dieselbe freigegebene Version und den gemeinsamen lokalen Zustand. SQLite hält auch die Importaufträge. Die Heimdienste übernehmen die Föderation.

## 3. Einstellungen je Installation

| Schlüssel | Bedeutung und Prüfung |
|---|---|
| `APP_ENV` | `development`, `test` oder `production`, explizit gesetzt. Produktion erzwingt `DEBUG=False` und deaktiviert Demo-Anmeldung sowie Testdatenbefüllung. |
| `PUBLIC_ORIGIN` | Eigene dauerhafte HTTPS-Origin ohne Pfad, Query oder Zugangsdaten. Quelle für Links, Karten, zugelassene Hosts, CSRF und OAuth-Callbacks. |
| `STATE_DIR` | Geschütztes lokales Verzeichnis mit `db.sqlite3` und `files/` für Originale, PDFs, Bilder und Karten. Auslieferung immer über die Rechteprüfung der App. |
| `TMPDIR` | Privater Arbeitsbereich, je Auftrag getrennt. Nur geprüfte Ergebnisse über einen privaten Zwischenschritt auf dem Zieldateisystem nach `files/` übernehmen. |
| `ACTION_TOKEN_DIR` | Ausschließlich für die Web-Worker: gemeinsames, geschütztes flüchtiges Verzeichnis außerhalb von `STATE_DIR`, Parserbereich und Sicherungen. Für direkte Heimaktionen erforderlich. |
| `DJANGO_SECRET_KEY_FILE` | Nur für berechtigte Prozesse lesbarer Django-Schlüssel. Die OAuth-Clientdaten liegen im MVP unverschlüsselt in SQLite; Datenbank und Sicherungen entsprechend schützen. Einmalig je Installation erzeugen, bei Update erhalten und geschützt sichern. |
| `TRUSTED_PROXIES` | Genaue Adressen bzw. Netze der eigenen Eingangsproxies. Keine pauschale Freigabe. Interne Probe mit zugelassenem Hostnamen. |
| `SITE_NAME`, `DEFAULT_LANGUAGE` | Lokaler Name und Standardoberfläche (`en`, alternativ `de`). Die Sprache eines Vortrags ist unabhängig davon. |
| `CONTACT_URL`, `PRIVACY_URL`, `RULES_URL` | Öffentliche Kontakt-, Datenschutz- und Regelseiten pro Betreiber. Voraussetzung vor Freischaltung echter Konten. |

Pflichtwerte werden beim Start validiert. Fehlt bei einem bestehenden Bestand ein Schlüssel, stoppt der Start. Der erste Besucher erhält keine Sonderrechte. Die [Aktionsberechtigungen](adr/0006-beteiligung.md) nur kurzzeitig geschützt vorhalten. Ist dies auf einem Zielsystem nicht möglich, zum Original verlinken.

Bis zur Abnahme nur synthetische Daten und freigegebene Testziele verwenden. `APP_ENV=test` erlaubt den wegwerfbaren Beispielbestand. Eine Demo-Authentifizierung darf an keinem öffentlich zugänglichen Dienst aktiv sein.

## 4. Prozesse und Schnittstellen

Kommandos verwenden Python und Gunicorn aus der gebauten virtuellen Umgebung im Release-Verzeichnis. Das Betriebssystem injiziert die Einstellungen. Es gibt keinen Plattformschalter im Fachcode.

| Aufgabe | Geplanter Aufruf | Vertrag |
|---|---|---|
| Vorprüfung | `python manage.py check --deploy` und `python manage.py check_import` | Einstellungen, Laufzeit, FTS5, Schriften und Parserisolation prüfen. Warnungen einzeln bewerten. |
| Migration | `python manage.py migrate --noinput` | Genau einmal vor Freigabe der neuen Prozesse, wiederholbar. |
| Web | `gunicorn config.wsgi:application --workers 2 --bind HOST:PORT` | Nur hinter dem eigenen Proxy erreichbar; Bind-Adresse bestimmt der Betreiber. |
| Import | `python manage.py run_imports` | Ein serieller Prozess, globaler Lock. Startbudget pro isolierter Parsergruppe: 1 GiB RAM und 180 Sekunden. Unterbrochene Importe kennzeichnen und bewusst neu starten. |
| Bereinigung | `python manage.py cleanup` | Stündlich, exklusiv, außer im Sicherungsfenster; abgelaufene Verfahren und temporäre Daten bereinigen. |
| Rollen | `python manage.py set_moderator ACCOUNT_ID` | Expliziter protokollierter Betriebsauftrag, nur für stark bestätigte lokale Konten. |
| Prüfung | `GET /health/` | `200` nach erfolgreichem Start mit lesbarer migrierter Datenbank und zugänglichem Dateiverzeichnis, sonst `503`; ohne sensible Details oder Netzaufrufe. Import und Platz getrennt überwachen. |

Alle langlebigen Prozesse laufen unprivilegiert. `SIGTERM` beendet die Annahme neuer Arbeit und hinterlässt einen eindeutig fortsetzbaren oder fehlgeschlagenen Auftrag. Logs auf stdout/stderr enthalten Zeit, Korrelations-ID, Status, Dauer und relevante Mengen. Dateiinhalte, Vorschläge, Suchtexte, Sitzungen, Tokens, Codes, Signaturen und OAuth-Parameter auch aus Proxy-Logs heraushalten. Fehler bei Jobs, Locks, Sicherungen und Prozessneustarts sichtbar melden.

HTTPS am vorgeschalteten Proxy erzwingen, Host und Forwarded-Header kontrollieren, keine direkte öffentliche Verbindung zum App-Port. Sichere Cookies und HSTS. Startwerte: maximal 105 MiB Requestgröße für 100 MiB Datei und Formularanteil, 300 sichtbare Folien. Die App prüft die Grenzen ebenfalls. Speicher für Originale, Derivate, Arbeitskopien und Sicherungen vor der Freigabe messen.

## 5. Freigabe und Update

1. Release-Hinweise, erlaubten Versionssprung, Konfigurations- und Schemaänderungen prüfen. Ausgangsversion, Commit und Rückfallweg festhalten. Pro Betreiber und Aktion eigene Freigabe.
2. Frischen Quellstand prüfen, neuen Build getrennt vorbereiten. Vor Migration die unten beschriebene Schreibpause einrichten und eine gemeinsame Sicherung prüfen. Beim ersten Start leere Datenbank verwenden.
3. Migration mit dem neuen Paket ausführen und Prozesse starten. Bei Fehler nicht für Schreibzugriffe öffnen. Wiederholter Start darf keine doppelte Befüllung oder Schlüsselrotation auslösen.
4. Health, CSS, Profil, Anmeldung, Import, Suche, bekannte Folie, Karte, Bildbeitrag, Kommentar und Abmeldung auf dem freigegebenen Testziel prüfen. Nach erster Installation Sicherung und Restore mit Beispieldaten nachweisen.
5. Bei Fehlschlag vorherige Version nur mit kompatiblem Schema erneut starten. Sonst Anwendung und zusammengehörige Daten aus der Sicherung isoliert wiederherstellen und prüfen. Erst dann zurückschalten. Seit der Sicherung erfolgte Änderungen und Löschungen vor Wiederöffnung abgleichen.
6. Version, Commit, Migrationsstand, Ergebnis, Backup-Referenz und Inventar je Installation protokollieren. In GitHub nur anonymisierte Ergebnisse.

### Gemeinsame Sicherung und isolierte Wiederherstellung

**Zielwerte:** höchstens 24 Stunden Datenverlust, Wiederanlauf innerhalb von vier Stunden. Vor dem Pilot Aufbewahrung und Löschung festlegen. Mindestens täglich verschlüsselt und unabhängig vom App-Server sichern. Vierteljährlich und vor riskanten Migrationen eine Wiederherstellung prüfen.

1. Schreibzugriffe, Import und Bereinigung pausieren. Gemeinsam SQLite, `files/`, Konfiguration und Schlüssel sichern. Arbeitskopien und befristete Aktionsrechte ausschließen.
2. Kopie vor dem ersten Start vom Netz isolieren. Mit passender Version wiederherstellen. Datenbank, Dateien, Zitat v1/17 und Suchtreffer v2/18 prüfen. Die Datenbank enthält die Verweise auf das Gespräch; die Beiträge selbst bleiben bei ihren Heimdiensten.
3. Alte Sitzungen verwerfen, spätere Sperren, Rückzüge und Löschungen vor Wiederöffnung abgleichen. Dauer und Ergebnis dokumentieren. Eine Testkopie darf keine echten Dienste kontaktieren.

## 6. Gleiche Prüfungen für beide Wege

- **Unabhängigkeit:** Zwei Betreiber installieren Release N unter unterschiedlichen Domains. B auf Linux arbeitet bei unerreichbarem A auf Cloudron, aktualisiert auf N+1 und behält Profil, Gesprächsverweis, v1/17, Schlüssel und Einstellungen. A bleibt auf N. Danach A ebenfalls aktualisieren. Eigene Folienlinks und OAuth-Callbacks müssen jeweils zur eigenen Origin gehören.
- **Lastprobe:** Startbudget 2 GiB RAM je Instanz, zwei Web-Worker und ein Importprozess. Player und Suche unter parallelen Zugriffen und während eines Imports prüfen. CPU, RAM-Spitze, Plattenbedarf, Antwortzeiten und SQLite-Lockfehler protokollieren.
- **Interoperabilität:** Die [Vorführung](ux/fediverse.md) mit freigegebenen Gegenstellen prüfen. Bleibt der Heimserver unerreichbar, müssen die eigenen Folien und die Suche verfügbar bleiben.
- **Reproduzierbarkeit:** Testvortrag in allen drei Formaten prüfen. Ein Betreiber muss die Installation mit öffentlichen Quellen, eigenen Ressourcen und eigener Konfiguration ohne private Unterlagen durchführen können.
- **Inventar:** CI erzeugt und validiert CycloneDX für Quellstand, Lockfiles und gebündelte Assets. Je Betriebsweg zusätzlich tatsächliche Systemkomponenten, Konverter, Schriften, gegebenenfalls Basis-Image und transitive Abhängigkeiten inventarisieren. Generator fixieren, bei Komponentenänderung neu erzeugen, Lizenz-/NOTICE-/Quellpflichten und Sicherheitsbefunde prüfen. Inventar und bekannte Lücken Commit und Build zuordnen. Das [Pitch-Inventar](../40C3/Material/Folien.cdx.xml) erfasst nur das Vortragsmaterial.
