## Why

The overview is one long gallery. Someone looking for the talks of 2009, of one person or of one conference has to filter first. Groups show this structure at a glance.

## What Changes

- The overview is grouped by year; a switch beside the heading offers people, events and tags.
- A strip with the name of the group separates the groups, and each starts a new row.

Non-goals: grouping search results or profiles, remembering the choice, new data fields, collapsing groups.

## Capabilities

### New Capabilities

- `talk-grouping`: groups on the overview.

### Modified Capabilities

None.

## Impact

`apps/talks/grouping.py`, `apps/talks/views_public.py`, overview templates, `static/app.css`, `static/app.js`. No migration, no new dependency.
