# Light slides

## Why

A real talk of 31 slides weighs 51 MB in the player. Nearly all of it is one background picture of 1920 × 1080, which the PDF converter puts into every vector graphic as PNG. Opening the talk loads the first three slides, more than 4 MB, which hurts on mobile data.

## What Changes

- Pictures inside vector graphics become WebP. Text and shapes stay vectors.
- Slides without a vector graphic are shown as WebP in the player.
- Vector graphics of published talks are made again once, without anybody having to do something.

Non-goals: smaller sizes for small screens, link cards and posts (Mastodon gets the PNG as before), the private preview.

## Capabilities

### New Capabilities

- `light-slides`: size of the slides the player loads.

### Modified Capabilities

None.

## Impact

`vectors.py`, `storage.py`, `importer.py`, the import worker, one new address `…/image.webp`. No migration, no new dependency (Pillow is already in use).
