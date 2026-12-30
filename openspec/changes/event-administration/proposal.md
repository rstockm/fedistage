## Why

Administrators may edit every event (ADR 0017) but find none in one place. Events without a public talk, such as typos, cannot be reached at all.

## What Changes

- The administration area gets a second page with all events and a search.
- Administrators can edit, merge double entries and delete events.

Non-goals: creating events without a talk, merging several at once, a history of changes.

## Capabilities

### New Capabilities

- `event-administration`: all events in the administration area.

## Impact

Two pages below `/verwaltung/`. No migration, no new dependency.
