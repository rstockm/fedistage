# ADR-0004: Statische Folien aus isolierter Dokumentverarbeitung

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Import und Betrieb
- Betroffene Guideline: GUIDELINES.md §§6.3, 8, 9.4; DATA-GUIDELINES.md §§5–7; OPERATIONS-GUIDELINES.md §§6–7
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

PPTX und ODP können lange konvertieren und aktive oder externe Inhalte enthalten. Ein einziger fehlerhafter Vortrag darf keinen Web-Worker auf unbestimmte Zeit binden. Der Auftrag muss unter verschiedenen Prozessmanagern identisch laufen.

## Entscheidung

- Jede Datei wird in einem privaten Auftrag geprüft. PDF ist das gemeinsame Zwischenformat. LibreOffice Impress exportiert PPTX und ODP ohne Notizen, ausgeblendete Folien und interaktive Effekte. Poppler erzeugt Seitenbilder und extrahiert Text pro Seite. Pillow erstellt skalierte Bilder und Linkkarten. Das Original bleibt unverändert.
- Die Werkzeuge und ein geprüfter freier Grundbestand an Schriften (Liberation, Carlito, Caladea, Noto) werden als Systemvoraussetzungen dokumentiert, installiert und inventarisiert. Nur nachweislich lizenzierte Fonts ausliefern. Ersetzungen melden; bei kritischen Abweichungen PDF-Export auf dem Ursprungsgerät empfehlen.
- Ein langlebiges Django Management Command verarbeitet nacheinander Aufträge aus SQLite. Der Prozess reagiert zeitnah und kann länger als ein Web-Request oder ein kurzes Scheduler-Intervall arbeiten. Der lokale Prozessmanager überwacht ihn und den Webdienst. Periodische Bereinigung ist ein eigenes, auf jedem Ziel aufrufbares Kommando.
- Nur der koordinierende Prozess hat Rechte auf Auftragsdaten. Unterprozesse für fremde Dokumente laufen mit minimalen Rechten, eigener temporärer Arbeitsumgebung und frischem LibreOffice-Profil, ohne Secrets, Zugriff auf Anwendungsdaten oder Netzwerk. Erlaubt sind benötigte schreibgeschützte Binärdateien, Bibliotheken, Fonts und das jeweilige Arbeitsverzeichnis. Auch PDF-Prüfung, Extraktion und Bilddekodierung fallen unter diese Grenze.
- Umsetzung im MVP: **bubblewrap** (keine Netz-, Prozess- und Nutzer-Namensräume zum Host, nur Systemverzeichnisse lesbar, ein Arbeitsverzeichnis schreibbar, keine Umgebungsvariablen) mit `prlimit` und Zeitlimit. Fehlt die Sandbox, wird der Import abgelehnt. Die von Poppler erzeugten PNGs liest Pillow mit Pixel-Grenze außerhalb der Sandbox. Ein eigener seccomp-Filter und Grenzen für Prozesszahl und Gesamtplatz (cgroups) sind vor dem öffentlichen Pilot zu prüfen. In Containern ohne User-Namespaces läuft dieser Weg nicht.
- Zweiter Weg für solche Hosts, so auf Cloudron bestätigt (`SANDBOX=landlock`, `apps/talks/jail.py`): **Landlock** (nur Systemverzeichnisse lesbar, ein Arbeitsverzeichnis schreibbar) und ein **seccomp**-Filter (nur Unix-Sockets, keine Zugriffe auf andere Prozesse, keine Änderung an Dateien außerhalb), dazu leere Umgebung, `prlimit` und Beenden der ganzen Prozessgruppe. Die Wahl ist ausdrücklich; ohne wirksamen Schutz wird nichts verarbeitet.
- Schwächer als bubblewrap: Parser laufen unter derselben UID wie die App; `/tmp` ist nicht les- oder auflistbar, Dateien mit bekanntem Namen darin ließen sich aber löschen (LibreOffice braucht dort seinen Socket). Unix-Sockets bleiben erreichbar, `stat` ist möglich. Der Kernel des Cloudron (5.15) bietet nur Landlock ABI 1.

## Alternativen

Gotenberg bietet eine HTTP-Schnittstelle zu LibreOffice, bringt hier aber einen zusätzlichen Dienst mit eigenem Schutz-, Update- und Inventarbedarf. Ein externer Dienst würde vor der Veröffentlichung Zugriff auf private Dateien erhalten. Eine synchrone Konvertierung im Request erschwert Abbruch und Wiederanlauf. Celery und Redis sind für einen seriellen Auftragspfad entbehrlich.

## Konsequenzen

Größeres Serverpaket, begrenzter Importdurchsatz, keine pixelgenaue Garantie für Office-Dateien. Die sichtbare Vorschau vor Veröffentlichung ist zwingend. Für lokale Player-Arbeit reichen generierte Beispieldaten. Die dauerhafte Ablage und Übernahme der geprüften Ergebnisse beschreibt [ADR-0009](0009-lokale-dateien.md).

## Verifikation

Gleiche Seitenfolge, bekannte Texte und Ergebnisse von PDF, PPTX und ODP vergleichen. Ohne reale Geheimnisse prüfen, dass ein Testprozess weder ein benachbartes Testverzeichnis noch eine Netzgegenstelle erreichen kann. Hängenden Auftrag abbrechen, Dienst neu starten, genau einen vollständigen Folienbestand freigeben. Lizenz- und SBOM-Prüfung der ausgelieferten Pakete.

## Ablösung

Scheitert die Isolation im Zielsystem oder wächst die Warteschlange dauerhaft, muss vor Öffnung des betroffenen Imports ein neues ADR eine getrennte Ausführung bewerten.
