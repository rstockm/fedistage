# The page rail by touch

## Why

On a phone the overview is one card wide: a hundred talks are already forty screens. Someone who wants to show "Podcasts in class" from 2014 on the way to the train swipes for a long time and does not know where they are. The page rail with its names, strip and way back up exists only on the desktop, because it opens on hover.

## What Changes

- On touch devices and in narrow windows, a **grip** appears at the edge (right at first) while a long grouped overview scrolls.
- **Dragging the grip** opens the names. Along the edge they run through the whole list (fast); moving inwards onto the names, they stand still (exact). Letting go jumps, beyond them calls it off.
- **Tapping the grip** opens the same names to scroll and tap, with "to the top" first. Nothing needs dragging.
- A button at the top of the names sends grip and names to the **other edge**; the browser remembers it.
- The heading of the current group stays at the top, as on the desktop.

The desktop stays as it is.

Non-goals: moving the page while dragging, vibration, a rail in the player or on profile pages, loading the overview in parts.

## Capabilities

### New Capabilities

- `page-rail`: adds touch to the capability introduced by the changes `page-rail` and `rail-scale`, which are implemented but not yet archived.

### Modified Capabilities

None.

## Impact

`setupRail` in `static/app.js`, the rail block in `static/app.css`, `_rail.html`, `tests/smoke.py`, style guide and README. No server logic, no migration, no new dependency.
