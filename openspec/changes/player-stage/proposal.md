## Why

The player flickers when paging (every slide is a new page), its controls lie below the fold, it has
no full screen, and title and meta data compete with the slide.

## What Changes

- The stage and its controls fit the window; title and meta data move below the stage as a caption.
- Paging and swiping happen in place; address and slide details follow.
- Full screen, with a window-covering fallback; layouts for phones upright and sideways.

Non-goals: following a live talk, slide animations, offline use.

## Capabilities

### New Capabilities

- `player-stage`: presenting and paging through the slides of a talk.
