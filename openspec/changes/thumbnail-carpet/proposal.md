## Why

The overview shows only the cover. Visitors want to glance through a talk without leaving the page.

## What Changes

- Each gallery card gets a second hit area, the slide pile, which unrolls thumbnails of all slides below its row.
- Thumbnails (400 px WebP) are made on first request.

Non-goals: preview in search results, changes to the player.

## Capabilities

### New Capabilities

- `thumbnail-carpet`: all slides of a talk as thumbnails inside the overview.

### Modified Capabilities

None.

## Impact

Gallery template, `static/app.css`, `static/app.js`, two read-only addresses (`folien/`, `thumb.webp`). No schema change.
