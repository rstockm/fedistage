# ADR-0009: Presentation files in local app storage

- Status: Proposed
- Date: 2026-12-20
- Responsible: data storage and operations
- Affected guideline: GUIDELINES.md §§2, 5, 8; DATA-GUIDELINES.md §§5, 6, 10; OPERATIONS-GUIDELINES.md §§6–8
- Supersedes: none
- Superseded by: none; extended by [ADR-0014](0014-speicher-backends.md): the files may also be in an S3-compatible store

## Context

An installation must be able to reliably provide its own slides, previews and old quotes.

## Decision

`STATE_DIR` contains `db.sqlite3` and `files/` with originals, presentation PDFs, slide images and cards. On Cloudron this store is under `/app/data`, on Linux for example under `/var/lib/fedistage`.

The app assigns internal file names. It confirms receipt only after complete storage and private assignment to the draft. The [import](0004-dokumentimport.md) processes an isolated working copy. Only complete versions are released. Every retrieval passes through the visibility check, also for cards and downloads.

## Alternatives

Nextcloud or an object store require additional credentials and a coordinated backup in the first setup. There is no need for that so far.

## Consequences

Measure space requirements and joint restoration of SQLite and files before the public pilot. The RAM budget says nothing about the disk space needed.

## Verification

Reopen a saved draft, protect the private preview against foreign access, check two versions and withdrawal. The [operational probe](../betrieb.md) covers restoration.

## Supersession

Decide anew if storage requirements or restore duration on the target host become too large.
