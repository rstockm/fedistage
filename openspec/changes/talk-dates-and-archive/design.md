# Design

## Context

`Talk` holds owner, current version and announcement; `Version` holds title, language and file and is immutable once published. Overview and profile order by `current.published_at`. The search index has one row per slide, with the title on the first slide. `manage.py demo` already runs files through the real import pipeline.

The archive in `var/slideshare/` (ignored by git) holds `manifest.json` and `pdf/<id>.pdf` for 37 talks, 320 MB. All files are below the limits of 100 MB and 300 slides.

Affected ADRs: [0004](../../../docs/adr/0004-dokumentimport.md) (sandbox, unchanged), [0007](../../../docs/adr/0007-statistik.md) (no own statistics), [0009](../../../docs/adr/0009-lokale-dateien.md) (local files). No new ADR: the fields are additive and cheap to change.

## Goals / Non-Goals

**Goals:** true dates in any precision, one simple migration, an import that can be repeated safely.

**Non-Goals:** a general import framework, further archive formats, background jobs for the import.

## Decisions

**Date as ISO text.** `Talk.date` is a `CharField(max_length=10, blank=True)` with `2009`, `2009-03` or `2009-03-25`. The length is the precision, text order is the wanted order, and the value fits `<time datetime>` directly. Rejected: `DateField` plus a precision field, which has to store an invented day.

**Fields on the talk, not the version.** `date`, `event` (200), `description` (5,000) and `tags` (500, separated by commas) sit on `Talk`. They can be corrected without breaking the immutability of versions. Rejected: a tag table; nothing needs it yet.

**Origin as its own table.** `Origin` has a one-to-one link to `Talk`: `service`, `url` (unique), `published_at`, `views`, `likes`, `downloads`, `counted_at`. Most talks have none. The unique address makes the import repeatable. These are fixed numbers from elsewhere, not a count of visits, so ADR-0007 is respected.

**Three inputs for the date.** Day (number), month (list with names) and year (number) in one `fieldset`. This works without script and avoids confusing 3/4 with 4/3. Rejected: `<input type="date">`, which demands a day, and free text. A helper `apps/talks/dates.py` parses, validates and formats; form, template filter and import share it.

**Where to edit.** One partial template on the draft page of a first version and on the manage page. The draft page of a later version leaves it out, because the values are public at once.

**Order.** The query sorts by the first non-empty value of talk date, day of `origin.published_at` and day of `current.published_at`, compared as text; ties by `current.published_at`. One helper serves overview and profile. Consequence: a new version of a dated talk no longer moves it to the top.

**Search.** Event, description and tags go into the `body` of the first slide's row. The index table stays as it is. Saving details of a published talk calls `index_version` in the same transaction; withdrawn talks are refused before that.

**Filters.** The fields belong to the ordinary search form (`form="search"`), so everything works as a plain GET request. With script, each change fetches the same address with `X-Fragment` and replaces only the results; the address follows with `replaceState`. `apps/talks/filters.py` reads the values, builds the choices from the published talks and narrows the query. Search receives the remaining talk IDs, because filtering after its limit of 50 hits would lose results. Rejected: filtering in the browser, which would need a second copy of the rules and all talks loaded.

**Import command.** `manage.py import_archive <directory> --owner <user@domain> [--only ID …] [--publish] [--dry-run]`

1. Check format, account and all entries. Archive IDs must be digits; the file path is built from the ID, never read from the manifest. The file must match the SHA-256 in the manifest.
2. Go through the talks from old to new. Talk, `Origin` and version are created in one transaction; the PDF is copied and `process_version` runs directly, as in `demo`.
3. An existing `Origin.url` decides: withdrawn or published is skipped, a ready draft is only published with `--publish`, a failed or interrupted version is processed again. Existing details are never written again.

If the address belongs to another account, the talk is reported as an error and left alone. `run_imports` puts versions in `processing` back into the queue when it starts. So the worker must not be restarted during an import. If the whole container restarts, the command ends too, the worker finishes the interrupted version as a private draft, and the next run of the command finds it.

**Permissions and data flow.** Only someone with shell access to the server can import. `--publish` replaces the rights checkbox, so the operator needs the owner's explicit consent. The command makes no network requests. The original PDF stays private, as for uploads. Names of people who liked or downloaded are not in the archive.

## Risks / Trade-offs

- Disk space and processing time for the 1,403 slides are unknown → import everything locally first, measure both, then decide about the server.
- The overview has no pages; 37 more cards make it long → images load lazily. Pagination is a separate task if the measurement calls for it.
- Four dates are only `likely` → the command names them; the owner corrects them under "Verwalten".
- An uploaded old talk no longer appears at the top → intended; the presenter still finds it under "Meine Vorträge", which stays ordered by creation.
- Rollback: the migration only adds. Reversing it deletes the new details and origins, but no talks or files; back up the database first.
