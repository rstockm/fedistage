## Why

Many talks have a short title and an explanatory subtitle. FediStage stores one title only, so the subtitle is either lost or glued onto the title, and the hierarchy of the two cannot be shown.

## What Changes

- A talk gets an optional subtitle (up to 200 characters), entered in the draft next to the title and editable later under "Manage", like date and event.
- The upload suggests a subtitle from the first slide; the presenter checks it in the private preview.
- Wherever visitors read the talk title as content, the subtitle follows it as a visibly subordinate second line.
- The subtitle is part of the link preview description, the suggested announcement and the slide search.
- One migration (additive, empty default). The task needs the `migration` label.

Not included: subtitles per version, a subtitle in the archive import, text on the link card image, and changes to existing talk titles.

## Capabilities

### New Capabilities

- `talk-subtitle`: entering, suggesting, showing and finding the subtitle of a talk.

### Modified Capabilities

None.

## Impact

`apps/talks` (model `Talk`, one migration, `suggest.py`, `importer.py`, `views_studio.py`, `search.py`), talk templates, `static/app.css`, `docs/styleguide.md`, translations, tests, README.
