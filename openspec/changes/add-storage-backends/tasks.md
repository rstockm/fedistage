# Tasks

Proposal and groups 2 to 4 are in one pull request, at the request of the author. No group needs the `migration` label.

## 1. Agreement

- [x] 1.1 Agree on ADR-0014 and the dependencies in #10. Evidence: decision in the issue, status of the ADR updated, note in ADR-0009.
- [x] 1.2 Name the S3-compatible service for the acceptance test: Garage.
- [ ] 1.3 Try `django-storages` with the planned connection settings against the Garage bucket, outside the app and with synthetic files, after approval. Evidence: result and Garage version in ADR-0014, without credentials; test files deleted.

## 2. Storage interface, local only

- [x] 2.1 Change `storage.py` to names and Django's storage API; adapt views, importer, `demo` and tests. Evidence: files of an existing `STATE_DIR` stay readable without a move.
- [x] 2.2 Keep import progress in `STATE_DIR/progress/` and create thumbnails during import. Evidence: tests for progress, restart of the worker and thumbnails of older versions.
- [x] 2.3 Create the version only after the upload is saved, and save `failed` before cleaning up. Evidence: test with a failing store for a new talk and for a new version of an existing talk.
- [x] 2.4 `api.upload_image` takes name and content; update `docs/schnittstellen.md`. Evidence: `make check`, `make smoke`. Both passed on Debian 13 in the review of `7abf974`.

## 3. S3-compatible store

- [x] 3.1 Add dependencies and settings with checks at startup. Evidence: tests for every missing or invalid value; `local` starts without S3 settings.
- [x] 3.2 Run the storage tests against both stores, including outage, missing file, draft and withdrawal. Evidence: `make check` without network.
- [x] 3.3 Write `check_storage`. Evidence: tests for success, wrong credentials and a publicly readable bucket; no secret in the output.
- [x] 3.4 Describe the variables in `docs/entwicklung.md` and `docs/betrieb.md`, add English texts in `django.po`. Evidence: all new messages appear in both languages.

## 4. Move and operation

- [x] 4.1 Write `copy_files`. Evidence: tests for both directions, repetition, interruption and a missing source file.
- [x] 4.2 Describe the move, permissions and backup for Linux and Cloudron.
- [ ] 4.3 Try the description. Evidence: a second person follows the text on a test instance.

## 5. Acceptance (only after explicit approval)

- [ ] 5.1 With synthetic data and the Garage bucket: import PDF, PPTX and ODP, publish, post an image to a test account, withdraw, interrupt the connection. Evidence: log without credentials in the pull request.
- [ ] 5.2 Measure response times and memory with two web workers during an import, then set waiting time and pause for a slow store. Evidence: numbers for `local` and `s3`.
- [ ] 5.3 Restore database and bucket together in isolation. Evidence: duration, known slide and search hit checked.
