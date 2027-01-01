## Why

Whoever finds a talk on FediStage cannot see whether the slides may be reused. A teacher who wants to show three slides of "Licht über dem Hackspace" in class has to ask, although the speaker would gladly allow it ([#14](https://github.com/rstockm/fedistage/issues/14)).

## What Changes

- Every newly published talk has a license: one of the six Creative Commons 4.0 licenses, CC0 1.0 or the Free Art License 1.3.
- The first upload of an account presets CC BY-SA 4.0, later ones the license of its newest upload.
- A picker shows what a license consists of: one slide whose four sides are switches for BY, NC, SA and ND. On phones the switches sit in the corners. Without script it is a plain list.
- The confirmation before publishing names the license.
- "Manage" changes the license of the current version at any time, without a new version.
- The player shows the license of the opened version with a link to its text.
- The personal link of a co-speaker shows the license before they answer; a later change needs no new consent.
- One migration (additive, empty default).

This deviates from #14, which asked for "not specified" as the preset: the maintainer decided that every talk shall have a license.

Not included: licensing existing or imported talks automatically, "all rights reserved", a reservation against AI training, the license in the announcement or picture posts, and search by license.

## Capabilities

### New Capabilities

- `talk-license`: choosing, presetting, changing and showing the license of the slides.

### Modified Capabilities

None.

## Impact

`apps/talks` (new `licenses.py`, model `Version`, one migration, `publishing.py`, `views_studio.py`, `demo`), templates for draft, "Manage", upload and player, new `static/license.js` and `static/license.css`, translations, tests, README, style guide, `docs/schnittstellen.md`. Drafts and survey: `docs/ux/license-picker/`.
