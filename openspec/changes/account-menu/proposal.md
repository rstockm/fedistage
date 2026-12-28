## Why

Wer beim Vortrag mitredet, sieht oben rechts eine abgeschnittene Kontoadresse und einen Knopf „Trennen“ ([Issue #17](https://github.com/rstockm/fedistage/issues/17)). Sam soll sich am eigenen Bild erkennen und ohne Anmeldung einen klaren Einstieg finden.

## What Changes

- Angemeldet: rundes Profilbild, sonst Initialen; Konto per Hover, Name und „Trennen“ per Klick.
- Nicht angemeldet: Knopf „Anmelden“.

Nicht-Ziele: Profilbilder speichern, Profilseite, neue Rechte.

## Capabilities

### New Capabilities

- `account-header`: Anzeige des Kontos in der Kopfleiste.

### Modified Capabilities

Keine.

## Impact

`templates/base.html`, `static/app.css`, `static/app.js`, `apps/talks/avatar.py`, `apps/fedi/oauth.py`.
