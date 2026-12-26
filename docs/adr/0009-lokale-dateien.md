# ADR-0009: Präsentationsdateien im lokalen App-Speicher

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Datenhaltung und Betrieb
- Betroffene Guideline: GUIDELINES.md §§2, 5, 8; DATA-GUIDELINES.md §§5, 6, 10; OPERATIONS-GUIDELINES.md §§6–8
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Eine Installation muss ihre eigenen Folien, Vorschauen und alten Zitate zuverlässig bereitstellen können.

## Entscheidung

`STATE_DIR` enthält `db.sqlite3` und `files/` mit Originalen, Präsentations-PDFs, Folienbildern und Karten. Auf Cloudron liegt dieser Bestand unter `/app/data`, auf Linux beispielsweise unter `/var/lib/fedistage`.

Die App vergibt interne Dateinamen. Erst nach vollständiger Ablage und privater Zuordnung zum Entwurf bestätigt sie den Eingang. Der [Import](0004-dokumentimport.md) verarbeitet eine isolierte Arbeitskopie. Nur vollständige Fassungen werden freigegeben. Jeder Abruf läuft durch die Sichtbarkeitsprüfung, auch bei Karten und Downloads.

## Alternativen

Nextcloud oder ein Objektspeicher erfordern im ersten Aufbau zusätzliche Zugänge und eine abgestimmte Sicherung. Dafür gibt es bisher keinen Bedarf.

## Konsequenzen

Platzbedarf und gemeinsame Wiederherstellung von SQLite und Dateien vor dem öffentlichen Pilot messen. Das RAM-Budget sagt nichts über den nötigen Plattenplatz aus.

## Verifikation

Gesicherten Entwurf erneut öffnen, private Vorschau vor fremdem Zugriff schützen, zwei Fassungen und den Rückzug prüfen. Die [Betriebsprobe](../betrieb.md) umfasst die Wiederherstellung.

## Ablösung

Neu entscheiden, wenn Speicherbedarf oder Wiederherstellungsdauer auf dem Zielhost zu groß werden.
