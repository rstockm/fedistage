# Mit dem eigenen Konto weiter

## Purpose

Menschen können anonym lesen und ihre bestehende Identität für die gewählte Aufgabe verwenden.

## ADDED Requirements

### Requirement: Ein Feld und Rückkehr zur Aufgabe

**MUST** – Ein Feld akzeptiert Fediverse-Adresse oder Profillink. Bei vorhandener Sitzung auf einem unterstützten Heimdienst genügt ein Besuch zur Autorisierung der gewählten Rechte. FediStage prüft Herkunft und Identität, fordert kein Passwort und legt nur bei der Vortragsverwaltung ein eigenes Konto an.

#### Scenario: Erster Upload

- **WHEN** Lea „Hochladen“ wählt, ihr Profil einfügt und die Identität beim Heimdienst bestätigt
- **THEN** sieht sie ihre Adresse und eine primäre Aktion „Ersten Vortrag hochladen“. Sie hat keine Schreibrechte erteilt.

#### Scenario: Als Gast antworten

- **WHEN** Sam im Player die direkte Antwort mit dem eigenen Konto autorisiert
- **THEN** bleiben Folie, beantworteter Beitrag und Text erhalten. Es gibt keine Registrierung und erst das bewusste Absenden veröffentlicht etwas.

#### Scenario: Abbruch oder falsche Identität

- **WHEN** die Autorisierung abgebrochen wird oder ein anderes Konto als das erwartete zurückkommt
- **THEN** entsteht kein Zugriff und es wird nichts versendet. Die Folie bleibt öffentlich lesbar.
