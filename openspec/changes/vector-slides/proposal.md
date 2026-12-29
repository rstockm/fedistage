# Proposal

## Why

The player shows each slide as a picture 1600 pixels wide. On large or high-resolution screens and when zooming in, text gets blurry.

## What Changes

- While paging through a talk, slides are vector graphics (SVG). Text stays sharp at any size, for PDF, PPTX, ODP and Keynote alike, without JavaScript and without a live edition.
- PNG stays for link cards, image posts and thumbnails, and as a fallback for single slides.
- Existing talks can be upgraded from their stored originals.

Non-goals: selectable text on the slide (the reading text stays below it), animations (a later step of [issue 52](https://github.com/rstockm/fedistage/issues/52)), sharper photos than the file contains.

## Capabilities

### New Capabilities

- `vector-slides`: sharp slides in the player.

### Modified Capabilities

None (`openspec/specs/` is still empty).

## Impact

`importer.py`, `storage.py`, image views and addresses, player, draft and manage templates, a command for operators, README, `docs/betrieb.md` (disk space). No migration, no new dependency: `pdftocairo` belongs to the installed Poppler tools.
