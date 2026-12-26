# Lokaler Import und private Vorschau

## Purpose

Lea kann vor der Veröffentlichung sehen, welche Inhalte andere lesen werden.

## ADDED Requirements

### Requirement: Ein privater Weg für drei Formate

**MUST** – Die App speichert die Datei geschützt im eigenen lokalen Speicher. Sie verarbeitet PDF, PPTX und ODP isoliert, ohne Netzwerkzugriff und mit Größen- und Zeitgrenzen. Nur der Eigentümer darf die Vorschau mit Folien und korrigierbarem Lesetext öffnen.

#### Scenario: Vom Original zur Vorschau

- **WHEN** Lea den Beispielvortrag in einem der drei Formate überträgt und nach der Speicherbestätigung wieder öffnet
- **THEN** kann sie unter „Meine Vorträge“ alle 20 Folien in Reihenfolge prüfen und die Bildbeschreibung ergänzen. Office-Notizen und ausgeblendete Office-Folien bleiben privat.

#### Scenario: Verarbeitung nicht möglich

- **WHEN** die Datei unlesbar ist oder die notwendige Prozessisolation fehlt
- **THEN** wird der Import sicher abgelehnt oder beendet. Lea erhält einen Hinweis und es entsteht keine öffentliche Seite oder Bildkarte.
