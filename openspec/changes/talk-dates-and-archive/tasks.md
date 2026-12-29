# Tasks

Three pull requests, each usable on its own: groups 1–2, group 3, group 4. Group 1 needs the `migration` label.

## 1. Data and dates

- [x] 1.1 Add `date`, `event`, `description`, `tags` to `Talk`, add `Origin`, create migration 0003. Evidence: migration runs forwards and backwards on a copy of the demo database.
- [x] 1.2 Add `apps/talks/dates.py`: parse, validate and format all three precisions in German and English. Evidence: unit tests including 29 February, missing month, year 1899 and more than one year ahead.
- [x] 1.3 Order overview and profile by the displayed date. Evidence: test with mixed precision, origin only, and no date.

## 2. Enter and show

- [x] 2.1 Partial form for details on the manage page and the first draft. Evidence: tests for saving, errors with kept input, foreign account (404), and no fields in the draft of a later version.
- [x] 2.2 Show date or labelled upload date on gallery card and talk page, plus event, description and tags on the talk page. Evidence: tests for all display cases and escaped HTML.
- [x] 2.3 Add English texts for the new lines only in `django.po`; update README. Evidence: `make check`.
- [x] 2.4 Check layout at desktop, tablet and phone width with long event names and 16 tags. Evidence: `make smoke` and a screenshot in the pull request.

## 3. Search and filters

- [x] 3.1 Index event, description and tags with the first slide, renew the index when details change, and turn the tags on the talk page into links. Evidence: tests for a hit, a removed tag, a draft and a withdrawn talk.
- [x] 3.2 Filter the overview and search by year, person, event, tag, language, conversation and material. Evidence: tests for each filter, combinations, unknown values and choices from published talks only.
- [x] 3.3 Filter area in the header with immediate effect, shareable address and a button without script. Evidence: `make smoke` with and without JavaScript, layout at 320, 768 and 1440 px.

## 4. Import

- [x] 4.1 Cover the interplay with `run_imports`, which requeues versions in `processing` when it starts. Evidence: test that a version finished by the worker is found by the next run and not created twice.
- [x] 4.2 Write `import_archive` with `--owner`, `--only`, `--publish` and `--dry-run`. Evidence: tests with a small invented archive for each scenario in the spec, including repetition, damage and withdrawal.
- [x] 4.3 Show the origin with its numbers on the talk page. Evidence: tests for zero values and separation from Fediverse numbers.
- [x] 4.4 Describe the archive format and the command in `docs/betrieb.md`. Evidence: the described calls work as written.
- [x] 4.5 Import all 37 talks locally; record disk space, duration and failures. Evidence: 1,403 slides in about 23 minutes (4 CPUs), about 1.4 GB of files including originals, no failures, second run creates nothing.
- [x] 4.6 The owner checks the four likely dates and the four talks with upload date only. Evidence: the owner accepts the remaining uncertainty (29 December 2026).

## 5. Operation (only after explicit approval)

- [x] 5.1 Compare the measured need with free space on the server, transfer the archive. Evidence: 69 GB free after the import. No Cloudron backup, by the owner's decision (29 December 2026); only the database was copied.
- [x] 5.2 Import and publish with the owner's consent; the owner chose to publish directly instead of drafts first. Evidence: trial run, then 37 of 37 talks published without errors, nothing announced.
- [x] 5.3 Delete the transferred archive from the server.
