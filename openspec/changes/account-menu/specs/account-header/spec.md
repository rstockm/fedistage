## ADDED Requirements

### Requirement: Konto in der Kopfleiste

Das System SHALL ein verbundenes Konto als rundes Bild zeigen. Die Kontoadresse MUST erst bei Hover, Fokus oder Klick erscheinen; das Menü MUST das Trennen anbieten.

#### Scenario: Smartphone

- **WHEN** Sam angemeldet ist, die Seite höchstens 640 px breit ist und Sam das Bild antippt
- **THEN** stehen „Meine Vorträge“ und „Neuer Vortrag“ im Menü statt in der Kopfleiste

#### Scenario: Mit Profilbild

- **WHEN** Sam mit Profilbild verbunden ist
- **THEN** zeigt die Kopfleiste das Bild, geladen von FediStage selbst

#### Scenario: Ohne oder mit unbrauchbarem Bild

- **WHEN** Sam kein eigenes Bild hat oder es nicht abrufbar ist
- **THEN** zeigt der Kreis die Initialen

### Requirement: Einstieg ohne Anmeldung

Das System SHALL ohne verbundenes Konto einen Knopf „Anmelden“ zeigen.

#### Scenario: Lesende Person

- **WHEN** eine Person ohne Konto eine Seite liest und „Anmelden“ wählt
- **THEN** führt die Anmeldung danach zu dieser Seite zurück
