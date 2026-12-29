# Proposal

## Why

Presentation files can only lie on the disk of the app server. An archive of 37 talks with 1,403 slides quickly takes up the space there. Operators who already have an S3-compatible store cannot use it ([#10](https://github.com/rstockm/fedistage/issues/10)).

Example: Lea's instance runs on a small server. The operator moves the files to a bucket of their hosting provider. Lea's addresses, previews and withdrawals work as before.

## What Changes

- The operator chooses the store for presentation files: `local` (default, unchanged) or `s3` with any endpoint.
- Uploads, import, slide images, cards, thumbnails and image posts work the same with both.
- If saving an upload fails, the presenter gets a message and no stuck draft remains. This also helps with a full local disk. A killed web process leaves no draft either.
- Two operator commands: `check_storage` tests access and privacy, `copy_files` copies existing files between the stores.

Non-goals:

- Several app instances or a database other than SQLite.
- Public or signed bucket addresses, a CDN.
- Both stores at the same time, or a choice per talk.
- Static app files; WhiteNoise keeps serving them.
- Deleting files of withdrawn talks. They stay stored as today; that is a separate question.
- Creating buckets, access rules or backups for the operator.

## Capabilities

### New Capabilities

- `file-storage`: choice of the store, protected delivery, behaviour on failure, check and move.

### Modified Capabilities

None. `openspec/specs/` holds no main specs yet. The sentence "in its own local storage" in the MVP change describes the default and stays there.

## Impact

- `apps/talks/storage.py`, importer, studio and public views, `demo`, `api.upload_image`, `config/settings.py`.
- New optional dependencies `django-storages` and `boto3` (extra `s3`).
- `deploy/env.sh` and `deploy/manage.sh`: management commands on Cloudron with the settings of the service.
- Web workers run with threads on Linux too, as already on Cloudron.
- No change to `models.py`, no migration, no new addresses.
- Documentation: `docs/betrieb.md`, `docs/linux.md`, `docs/cloudron.md`, `docs/entwicklung.md`, `docs/schnittstellen.md`.
- The open task `import_archive` of `talk-dates-and-archive` stores files too and must use the same interface.
