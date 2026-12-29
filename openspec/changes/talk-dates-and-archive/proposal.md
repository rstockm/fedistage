# Proposal

## Why

FediStage knows when a file was published, but not when the talk was given. Someone who brings a talk from 2007 sees it appear as brand new. A presenter with 37 talks on Slideshare (2007 to 2025) cannot move them without losing their place in time, their description and their history.

Example: "Fit für die digitale Bibliothek? (2007)" was uploaded to Slideshare in 2012 and has 844 views there. In FediStage it should read "2007", stand among the talks of 2007 and name its origin.

## What Changes

- A talk can carry a date as precise as it is known: day, month or only the year. Optional, together with the name of the event.
- The overview and profiles order talks by this date instead of by publication.
- A talk can carry a description and tags. Search finds them.
- The search field gets a filter area by year, person, event, tag, language, conversation and material, with immediate effect on the talks below.
- An operator command imports a prepared archive (`var/slideshare/`) for one account: files, dates, events, descriptions, tags, and the origin with its address, upload time and final numbers.
- The talk page names the origin: "Zuerst auf Slideshare, 16. Mai 2012 · 844 Aufrufe".

Non-goals:

- Import from Slideshare through the web interface or for other people's accounts.
- Counting views in FediStage, or adding old numbers to Fediverse reactions.
- Announcing imported talks in the Fediverse. The presenter does that for single talks.
- Showing licence, categories, daily view numbers or the AI descriptions made by Slideshare. They stay in the archive.
- A graphical timeline.

## Capabilities

### New Capabilities

- `talk-dates`: date of a talk in varying precision, its event, display and order.
- `talk-details`: description and tags of a talk, maintained by the owner and found by search.
- `talk-filters`: filter area of the overview, combined with search.
- `archive-import`: import of a prepared archive with the origin of each talk.

### Modified Capabilities

None. `openspec/specs/` holds no main specs yet.

## Impact

- `apps/talks/models.py` and one additive migration (label `migration`, only one open at a time).
- Queries for overview and profile, search index, draft and manage pages, player, gallery card, `django.po`, a few lines in `static/app.css`.
- New management command `import_archive`. No new dependency.
- Existing talks keep their addresses. Without a date they are ordered as before and show their labelled upload date.
- Disk space: every slide is stored as image and card. The need for the whole archive is measured locally before anything reaches a server.
