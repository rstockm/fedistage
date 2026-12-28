# Betriebsweg B · Cloudron CLI mit Server-Build

**Unser vorgesehener Betriebsweg für den Pilot nach der MVP-Vorführung.** Die Befehlsformen für Installation, Status, Backup und Update sind gegen die Hilfe der Cloudron CLI 9.0.3 geprüft. Ein installierbares Paket und die praktische Betriebsprobe stehen noch aus. 

**Stand 28. Dezember 2026:** Version 0.2.4 (Konto in der Kopfleiste) läuft als Testinstanz auf <https://fedistage.wolkenbar.de>, installiert mit `cloudron install` direkt aus dem lokalen Arbeitsverzeichnis (noch ohne Git-Tag). Das Paket besteht aus `Dockerfile`, `CloudronManifest.json`, `.dockerignore` und `deploy/start.sh`; `start.sh` überwacht Web und Import und beendet den Container, wenn einer ausfällt. Cloudron verbietet User-Namespaces, der Import nutzt deshalb `SANDBOX=landlock` ([ADR-0004](adr/0004-dokumentimport.md)). PDF, PPTX und ODP wurden auf dem Server verarbeitet, die Sicherung bei früheren Updates lief durch. Das Update auf 0.2.2 lief ohne Sicherung (`--no-backup`), weil auf dem Sicherungsziel der Platz fehlte. Die Wiederherstellung ist nicht erprobt. Die folgenden Abschnitte beschreiben darüber hinaus den Sollzustand (u. a. Release-Tags, Scheduler, Supervisor), der noch nicht umgesetzt ist.

Update: Version im Manifest erhöhen, `make check`, dann `cloudron update --app fedistage.wolkenbar.de`.

 Es gelten die [gemeinsamen Einstellungen, Release- und Prüfschritte](betrieb.md).

## 1. Abbildung des gemeinsamen Pakets

Die CLI überträgt den frischen Quellstand aus GitHub. Cloudron führt die Bauanweisung auf dem Server aus. Es sind weder lokale Docker-Kommandos noch eine Registry nötig.

| Cloudron-spezifischer Teil im Repo | Aufgabe |
|---|---|
| `CloudronManifest.json` | Manifest v2, stabile App-ID, Release-SemVer ohne `v`, `httpPort: 8000`, `healthCheckPath: /health/`, zunächst `memoryLimit: 2147483648`, `localstorage` und Scheduler. Kein SSO-Zwang. |
| `Dockerfile` | Basis-Images per Digest, gemeinsamer Build, Systemprogramme einschließlich `sqlite3`, Supervisor und unprivilegiertes Dienstkonto. |
| `.dockerignore` | `.git`, `.env`, lokale Daten, Caches, virtuelle Umgebungen und `40C3/` ausschließen. Manifest, Bauanweisung, Lizenzen und Laufzeitquellen einschließen. |
| `start.sh` und `deploy/cloudron/` | Plattformwerte auf die gemeinsamen Einstellungen abbilden, Verzeichnisse einrichten, einmalige Schlüsselbereitstellung, Prüfung, Migration, Prozessaufsicht und Signalweiterleitung. |

`STATE_DIR=/app/data`, geschützte Präsentationsdateien unter `/app/data/files/`, `TMPDIR` in einem privaten Unterverzeichnis von `/tmp`. Laufzeitkonfiguration und ein flüchtiges, privates `ACTION_TOKEN_DIR` unter `/run`. Schlüssel pro Instanz geschützt unter `/app/data` bereitstellen. `localstorage.sqlite.paths` nennt `/app/data/db.sqlite3` und jede zusätzlich eingeführte SQLite-Datei. Die 2 GiB sind ein RAM-Budget. Den Platz für Präsentationen und Sicherungen separat messen.

`APP_ENV=production` für den regulären Betrieb. Eigene `PUBLIC_ORIGIN` gegen die konfigurierte App-Domain prüfen. Nur den tatsächlichen Plattform-Proxy als vertrauenswürdig konfigurieren. Die App lauscht intern auf `0.0.0.0:8000`. TLS terminiert am Proxy. Interner HTTP-Healthcheck ohne erzwungenen HTTPS-Redirect und mit kontrollierter Hostprüfung. Etwaige Django-Warnung zur TLS-Terminierung separat beurteilen.

Das Startskript darf für Dateirechte kurz privilegiert laufen. Migration, Web und Import laufen unprivilegiert. `exec` übergibt die Kontrolle an die Prozessaufsicht, die beide Dienste überwacht und Signale weiterleitet. Der Scheduler führt das gemeinsame Bereinigungskommando mit derselben Konfiguration aus. Eine neue CLI-Exec-Sitzung erbt keine nur im Startskript exportierten Werte.

## 2. Installation

Voraussetzungen sind ein eigenes Cloudron mit Custom-App-Rechten, eine freie Domain und die Cloudron CLI (`npm install -g cloudron`, beim Release geprüfte Version beachten). Fehlt der globale Binärlink, in jedem Befehl `cloudron` durch `node "$(npm root -g)/cloudron/bin/cloudron"` ersetzen. Beispiel:

```sh
node "$(npm root -g)/cloudron/bin/cloudron" status --app slides.example.org
```

Nach Vorprüfung und ausdrücklicher Freigabe im sauberen Arbeitsbaum des Tags, mit eigenen Domains:

```sh
cloudron login my.example.org
cloudron install --location slides.example.org --env PUBLIC_ORIGIN=https://slides.example.org
cloudron status --app slides.example.org
curl --fail --silent --show-error https://slides.example.org/health/
```

Betreiberangaben aus dem Betriebsvertrag konfigurieren, für den Seitenfuß:

```sh
cloudron env set --app slides.example.org IMPRINT_URL=https://example.org/impressum PRIVACY_URL=https://example.org/datenschutz
```

Danach `200` ohne Umleitung, CSS und Kernfunktionen prüfen. Erst ein erfolgreicher Backup-Lauf einschließlich SQLite, `/app/data/files/`, Schlüsseln und zugeordneter Konfiguration sowie eine isolierte Wiederherstellungsprobe schließen die Betriebsprüfung ab. Fehlen notwendige Einstellungen, Ursache beheben und erneut prüfen.

## 3. Update und Rückfall

Nach Auswahl des neuen GitHub-Releases Vorprüfung wiederholen, Änderungen und Rückfall dokumentieren. Vor der Sicherung Schreibzugriffe, Import und Bereinigung pausieren. Im frischen Arbeitsbaum des neuen Tags:

```sh
cloudron status --app slides.example.org
cloudron backup create --app slides.example.org
```

Erfolg der Sicherung kontrollieren. Danach das freigegebene Update am selben Ziel ausführen:

```sh
cloudron update --app slides.example.org
cloudron status --app slides.example.org
curl --fail --silent --show-error https://slides.example.org/health/
```

Cloudron baut erneut aus dem Quellstand. Kein Überspringen der integrierten Sicherung. Einstellungen und App-Identität beibehalten, Datenmigration und gemeinsame Funktionsprobe kontrollieren. Bei Fehlschlag letzten funktionierenden Stand mit passendem Schema bzw. passender Cloudron-Sicherung wiederherstellen und isoliert prüfen. Das Inventar muss den tatsächlichen Server-Build einschließlich Systemkomponenten abdecken.
