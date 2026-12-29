## Why

The overview does not show which talks are being discussed.

## What Changes

- The foot of a talk card shows likes, boosts and comments of the announcement as icons with numbers.

Non-goals: numbers on slide hits, sorting by them, counts of the first publication elsewhere, storing them in the database.

## Capabilities

### New Capabilities

- `overview-stats`: reactions on talk cards.

### Modified Capabilities

None.

## Impact

Card template, `static/app.js`, `static/app.css`, one fragment address `/p/<talk>/zahlen/`. No migration, no new dependency.
