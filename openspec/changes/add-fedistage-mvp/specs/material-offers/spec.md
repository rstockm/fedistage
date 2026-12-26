# Ein Link als Materialvorschlag

## Purpose

Das Publikum kann Aufnahmen und Fotos mit Zustimmung der vortragenden Person verlinken lassen.

## ADDED Requirements

### Requirement: Privat vorschlagen und bewusst verlinken

**MUST** – Eine bestätigte Identität kann einen öffentlichen HTTPS-Link am Vortrag oder an der aktuellen Folie privat vorschlagen. Nur Absender und Vortragende sehen die Anfrage. Ausschließlich ein angenommener Link erscheint öffentlich. Beide Seiten können ihn entfernen. Die Medien bleiben auf ihrem Ursprungsdienst.

#### Scenario: PeerTube ab 12:43

- **WHEN** Robin den Zeitlink zu v1/17 einfügt und Lea ihn annimmt
- **THEN** öffnet der Verweis die Aufnahme an der gewünschten Stelle. Der Link bleibt bei v1/17 und der Player lädt beim Lesen keine fremden Medien.

#### Scenario: Pixelfed anbieten

- **WHEN** Jo einen öffentlichen Pixelfed-Beitrag vorschlägt
- **THEN** kann Lea den Link annehmen oder ablehnen. Nach Ablehnung oder späterer Rücknahme ist kein Verweis öffentlich. Das Original bleibt unverändert.
