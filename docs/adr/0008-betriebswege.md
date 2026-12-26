# ADR-0008: Gemeinsame Laufzeit mit zwei dokumentierten Betriebswegen

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Release und Betrieb
- Betroffene Guideline: GUIDELINES.md §§3.2, 5, 8, 9.4, 12; OPERATIONS-GUIDELINES.md §§5.2–8
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

[ADR-0001](0001-verteilung.md) verlangt ein vollständiges GitHub-Repo und freie Wahl der Serverumgebung. Die Framework-Vorgaben für Service Apps beschreiben standardmäßig nur Cloudron. Webdienst, Import und Verwaltung benötigen außerhalb davon dieselben Sicherheiten.

## Entscheidung

Die offizielle Quelle ist ein versionierter GitHub-Quellstand mit Python-Paket, Frontendquellen, Lockfiles, Migrationen und dokumentierten Systemvoraussetzungen. Die Assets werden auf allen Zielsystemen aus denselben Quellen gebaut. Es gibt keine abweichenden Funktionspakete, Plattform-Branches, eingebauten Domains oder Pflichtabfragen an einen zentralen Dienst.

Die App kennt ausschließlich den [gemeinsamen Vertrag](../betrieb.md): Einstellungen über Umgebungsvariablen und geschützte Schlüsseldateien, HTTP/WSGI, Importprozess, Verwaltungskommandos, Signale, Gesundheitsprüfung und Logs. Ein Betreiber kann diese Schnittstellen auf einen anderen Prozessmanager abbilden. Die lokale Entwicklung und die Tests benötigen keine Cloudron-Variablen.

Für die Betriebsfreigabe nach der MVP-Vorführung dokumentieren und testen wir zwei Wege:

1. **[Linux](../linux.md):** Referenz Debian 13, systemd für Prozesse und Timer, nginx für HTTPS, lokale Dienstkonten und Sicherung durch den Betreiber.
2. **[Cloudron](../cloudron.md):** unsere Instanz. CLI mit Server-Build aus demselben Quellstand, Plattform-Proxy, Supervisor, Scheduler und Sicherung über die Plattform.

Außerhalb von Cloudron ersetzen dokumentierte Hostpfade, eigene Sicherungen und systemd die Vorgaben zu `/app/data`, Addons und Scheduler. Funktionsumfang, Mindestschutz, Tests und Wiederherstellungsziele gelten unverändert. Die [lokale Ablage](0009-lokale-dateien.md) folgt auf beiden Wegen derselben Struktur.

## Alternativen

Ein vorgeschriebenes Containerformat würde die Betriebsentscheidung vorwegnehmen. Separate Anwendungspakete pro Plattform erschweren Sicherheitsupdates. Ein universeller Installer müsste zahlreiche lokale Entscheidungen zu TLS, Rechten und Pfaden erraten.

## Konsequenzen

Zusätzlicher Aufwand für zwei Betriebshandbücher und eine gemeinsame Testmatrix. Plattformanpassungen gehören nur in Startskripte, Prozessdefinitionen, Build- und Betriebsdokumente. Systempakete können abweichen; relevante Versionen und Rendervergleich gehören zum Release. Weitere Installationswege sind willkommen, sobald die Prüfungen nachvollziehbar sind.

## Verifikation

Ein einziger Tag durchläuft bei zwei Betreibern Neuinstallation, Update vom Vorgänger, Ausfall, Backup und Wiederherstellung. Ohne Cloudron-Umgebung und unter frei gewählten Pfaden muss die normale Linux-Installation alle Funktionen ausführen können. Die Cloudron-Installation darf kein lokal gebautes Image voraussetzen.

## Ablösung

Erfordert eine Funktion zusätzliche Systemdienste oder verhindert eine Zielplattform die Schutzmaßnahmen, ist vor einem Architekturwechsel oder der Einstellung eines Betriebswegs ein Nachfolge-ADR nötig.
