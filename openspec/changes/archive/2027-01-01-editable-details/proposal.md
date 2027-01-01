## Why

After publication a presenter can correct date, event, description, tags and hashtag, but not the title, the language or the image descriptions. A typo in a title can only be fixed by uploading a new version. People expect to correct all details at any time.

## What Changes

- "Manage" also offers title and slide language, and in a section of its own the image descriptions of the current version.
- Corrections apply at once, without a new version. File, slides, reading text, version number and addresses stay fixed.
- No migration.

Not included: the subtitle of a talk (own change `talk-subtitle`), corrections to older versions, editing the reading text, a history of corrections, changing posts already sent to the Fediverse, and the subtitle of an event.

## Capabilities

### New Capabilities

- `talk-corrections`: correcting title, language and image descriptions of a published talk.

### Modified Capabilities

None.

## Impact

`apps/talks`: `publishing.py`, `views_studio.py` and the docstring in `models.py`. Template `manage.html`; translations, tests, README. No new dependency, address or permission.
