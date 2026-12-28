## ADDED Requirements

### Requirement: Angemeldet bis zur Abmeldung

Das System SHALL Anmeldung und erteilte Schreibfreigabe bis zur ausdrücklichen Abmeldung nutzbar halten, auch nach Schließen des Browsers. Die Frist MUST 400 Tage ab der letzten Nutzung betragen.

#### Scenario: Rückkehr nach Wochen

- **WHEN** Sam einen Monat nach der Zustimmung ohne Neustart des Dienstes boostet
- **THEN** wird die Aktion ohne neue Autorisierung ausgeführt

#### Scenario: Abmeldung

- **WHEN** Sam sich abmeldet
- **THEN** wird das Token lokal gelöscht und beim Heimserver widerrufen

#### Scenario: Frist abgelaufen

- **WHEN** ein Token 400 Tage ungenutzt war
- **THEN** wird es beim nächsten Zugriff oder Speichern gelöscht und soweit möglich widerrufen

### Requirement: Eine Zustimmung für Reaktionen

Das System SHALL für Gefällt mir, Boost und Antwort gemeinsam um Zustimmung bitten und dies vorher erklären. Das Bildrecht MUST NOT darin enthalten sein.

#### Scenario: Erst Gefällt mir, dann Antwort

- **WHEN** Sam Gefällt mir zugestimmt hat und danach antwortet
- **THEN** ist keine weitere Autorisierung nötig

### Requirement: Abgelehntes Token

Das System SHALL ein vom Heimserver mit HTTP 401 abgelehntes Token verwerfen und die Zustimmung neu anfragen, ohne eingegebenen Text zu verlieren.

#### Scenario: Zugriff beim Heimserver entzogen

- **WHEN** Sam den Zugriff beim Heimserver entzogen hat und boostet
- **THEN** führt FediStage zur neuen Autorisierung
