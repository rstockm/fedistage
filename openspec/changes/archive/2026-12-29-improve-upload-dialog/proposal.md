# Proposal

## Why

Lea has just given "Licht über dem Hackspace" and wants to get the slides online. Today the first form asks for title and language, and the next page has empty fields, although much of this is already written on the first slide ([#44](https://github.com/rstockm/fedistage/issues/44)).

## What Changes

- Step 1 takes only the file, in a drop area that also works as an ordinary file field. With JavaScript the transfer starts as soon as a file is chosen or dropped.
- Title and language leave step 1. Both move to the private preview.
- While processing the file, FediStage reads title, language, date, event, description and tags from it, as far as it can.
- The private preview shows these values in the ordinary fields. Lea corrects them and fills the gaps. Nothing becomes public before she publishes.
- While the file is processed, the newest slide appears beside the progress bar.
- Date, event and tags get a date picker and searchable lists.
- A new version of an existing talk starts with the title and language of the current one. Its details are not touched.

Non-goals: link to a recording and data from it (proposed in [#42](https://github.com/rstockm/fedistage/pull/42)), text recognition in images, language models or outside services, the creation date of the file, the author named in the file, new fields such as a license.

## Capabilities

### New Capabilities

- `upload-wizard`: how a presenter gets from a file to a private draft with checked details.

### Modified Capabilities

None (`openspec/specs/` is still empty).

## Impact

`apps/talks/importer.py`, a new module `apps/talks/suggest.py`, `views_studio.py`, the upload and draft templates, `static/app.js`, a few lines in `static/app.css` and `django.po`, tests, smoke test, README and `docs/ux/erstes-hochladen.md`. No migration, no new dependency, no new system package, no ADR.

Open pull requests [#40](https://github.com/rstockm/fedistage/pull/40) (storage) and [#42](https://github.com/rstockm/fedistage/pull/42) (links) touch some of the same files. Whichever merges later has to adapt.
