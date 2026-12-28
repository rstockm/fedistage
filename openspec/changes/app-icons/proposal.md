## Why

The favicon was only a transparent SVG: weak on light tab bars, and phones had no icon for the home screen.

## What Changes

- Icon set of the Orbit mark on a dark tile: SVG, ICO, Apple touch icon, 192/512 px and maskable.
- Web app manifest, so that FediStage opens standalone from the home screen.
- Non-goals: no service worker, no offline use, no push.

## Capabilities

### New Capabilities

- `app-icons`: icons and home screen installation.

## Impact

`static/`, `templates/base.html`. No data or dependency changes.
