# The page rail with thousands of talks

## Why

The page rail draws one mark per talk. That is exact and pleasant for a hundred talks. A shared instance with a thousand talks has more rows than the window has pixels: the marks run into a grey bar, and a speaker with a single talk, say "Podcasts in class" from 2014, becomes a target of less than one pixel. Whoever looks for that talk should still hit it at once.

## What Changes

Nothing as long as today's marks fit. Only when they do not:

- **Heat strip:** the marks give way to a strip of fine lines; brightness instead of length tells how many talks lie on a stretch. The room this frees gives every group a readable name as long as the names fit.
- **Two zones:** a click on a name leads to the group, a click on the strip to that very place, with the talk named beforehand.
- **Second gear:** when the names no longer fit either, the open rail shows a section of them at full size. Along the strip the section runs through all groups (fast); on the names it stands still (precise), and the wheel moves it on.
- Scrolling stays smooth with thousands of talks, because places are read once instead of on every scroll.

Non-goals: phones and tablets, dragging, a different look for short lists, loading the overview in parts (see the design for the limit this sets), a finer division within a group such as months.

## Capabilities

### New Capabilities

- `page-rail`: adds the behavior for long lists to the capability introduced by the change `page-rail`, which is implemented but not yet archived.

### Modified Capabilities

None.

## Impact

`setupRail` in `static/app.js`, the rail block in `static/app.css`, `tests/smoke.py`, style guide and README. No server logic, no migration, no new dependency.
