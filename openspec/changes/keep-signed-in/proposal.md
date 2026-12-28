## Why

Wer während eines Vortrags und Tage danach reagiert, muss sich ständig neu beim Heimserver autorisieren ([Issue #9](https://github.com/rstockm/fedistage/issues/9)). Sam soll nach einer Zustimmung bis zur Abmeldung weiterreagieren können, auch wenn der Browser lange zu war.

## What Changes

- Sitzung und Schreib-Token gelten bis zur Abmeldung (400 Tage ab letzter Nutzung, Grenze der Browser).
- Gefällt mir, Boost und Antwort teilen eine Zustimmung.
- Widerruf beim Heimserver auch bei Ablauf, Ersatz und Kontowechsel; abgelehnte Token führen zu neuer Zustimmung.

Nicht-Ziele: Tokens dauerhaft oder in Sicherungen speichern, Neustarts überbrücken, Migration.

## Capabilities

### New Capabilities

- `fediverse-session`: Dauer von Anmeldung und Schreibfreigabe.

### Modified Capabilities

Keine (`openspec/specs/` ist noch leer).

## Impact

`apps/fedi/tokens.py`, `apps/talks/` (Middleware, Views, Rechte), Einstellungen, Anmeldeseite, ADR-0006, `docs/schnittstellen.md`.
