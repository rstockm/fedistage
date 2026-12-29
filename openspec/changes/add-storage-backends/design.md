# Design

## Context

`apps/talks/storage.py` returns `Path` objects below `FILES_DIR`. Importer, views, `demo` and `api.upload_image` open, list and create these paths directly. Web and import worker share `STATE_DIR` because of SQLite.

Affected ADRs: [0014](../../../docs/adr/0014-speicher-backends.md) (this decision), [0009](../../../docs/adr/0009-lokale-dateien.md) (local files), [0004](../../../docs/adr/0004-dokumentimport.md) (sandbox, unchanged), [0008](../../../docs/adr/0008-betriebswege.md) (same app on all ways of operation).

## Goals / Non-Goals

**Goals:** one code path for both stores, unchanged local layout, visible errors.

**Non-Goals:** an own storage abstraction, asynchronous uploads, a cache of S3 files on the app server.

## Decisions

**Django's storage API.** `STORAGES` has the entries `local` and, if configured, `s3`; `FILES_STORAGE` names the one in use. `apps/talks/storage.py` is the only module that talks to them. It hands out names such as `<talk>/<version>/slide-001.png` instead of paths. `LocalStore` is a small subclass of `FileSystemStorage`: Django truncates an existing file and then writes into it, we write a temporary file and rename it. All files now get mode 0600; so far only thumbnails had it, the rest followed the umask.

**Settings.** `FILES_STORAGE` and the `S3_…` values in the [operating guide](../../../docs/betrieb.md). Missing or invalid values stop the start. S3 values are also checked while `local` is in use, so that a move can be prepared. AWS credentials on the host are ignored, including `AWS_SESSION_TOKEN`. Endpoint and credentials come only from the operator, so the SSRF protection for foreign addresses in `apps/fedi/http.py` does not apply here.

**Connection.** Checksums `when_required`, signature version 4, connect timeout 5 s, read timeout 20 s, `total_max_attempts=2`. Reading needs one request per file instead of the three of `django-storages`. Files above 16 MB go to a temporary file instead of memory. All failures become one `StorageUnavailable`; other modules do not know the library.

**A hanging store.** One request may take about 50 s. A thumbnail carpet would occupy all threads. Therefore each web process lets at most two requests wait for the store. Whoever gets no slot within 2 s receives `503`. After three failures in a row, including missing slots, all further images answer `503` at once for 15 s. Any answer from the store resets the count; after a pause, one failure starts the next. The values are provisional until the measurement with Garage. This needs threads: `docs/linux.md` now starts four per worker, as on Cloudron. With `local` the limit does not apply.

**Upload.** The web request writes the file to `STATE_DIR/incoming/` and only then creates talk and version, already `queued`. If writing fails or the process is killed, no draft exists. The worker looks every hour and removes files without a version once they are a day old. The upload never waits for S3.

**Import.** The worker checks its own copy, hands the original to the store and renders. Each finished slide is stored as image, card and thumbnail. The local original stays until the import has ended, so a restarted worker can repeat it at any point, even after a change of the store. A repeated import overwrites the same names.

**Failure during import.** The worker repeats a failed call to the store up to three times, after 2, 10 and 30 s. Time spent on storing slides does not count towards the 15 minutes for an import. If the store stays away, `failed` is saved first, then the worker deletes what it has stored, up to the known number of slides. If the store refuses that too, files remain there and the log names the version. The worker continues, and the import is not repeated.

**Progress.** Counting cards would mean one listing of the bucket per status request. Instead the worker writes finished and expected slides to `STATE_DIR/progress/`. No database field, therefore no migration.

**Thumbnails.** They are created during import. For older versions they are still made on first request.

**Delivery.** Visibility check first, then `ETag`, then the store. The app reads the image completely before it starts the response; an outage therefore becomes a clean `503` with `Cache-Control: no-store` and not a truncated image. A missing file is `404`.

**Image post.** `api.upload_image` takes file name and content instead of a path. If the image cannot be read, the presenter gets a message and nothing is posted.

**Health.** `/health/` keeps checking only database and local directory. The [contract](../../../docs/betrieb.md) excludes network calls, and restarting the app does not repair a store.

**`check_storage`.** Writes, reads and deletes a random test file and checks that missing files are recognised. With `s3` it also requests the file without credentials and fails if it is readable. Only 401 or 403 counts as private; any other answer ends the check with an error. It never prints the secret.

**`copy_files --from local --to s3`** (and back). It takes the names of finished versions from the database and compares SHA-256, also for files that already exist at the target. A copy that differs is replaced; if it still differs, it is removed and the command stops. Missing thumbnails are fine. Unfinished imports are counted and left out, failed drafts are ignored. It deletes nothing at the source.

**Move without stopping.** On Cloudron web and import cannot be stopped separately. Finished files do not change, so the copy runs while the app is in use: copy, switch, copy the rest. Images of talks imported in between are missing until the second run ends.

**Commands on Cloudron.** `deploy/env.sh` holds the values that `start.sh` used to export itself; `deploy/manage.sh` runs a command with the same values and user. The secret lies in `/app/data` and is part of the platform backup, like the Django key.

**Garage as the first service.** According to its [compatibility list](https://garagehq.deuxfleurs.fr/documentation/reference-manual/s3-compatibility/), Garage offers path-style addresses, signature version 4, multipart uploads and `ListObjectsV2`. It has no ACLs, no bucket policies and no object versions. Consequences:

- The app sends no ACL. Region is the value configured on the server, usually `garage`.
- Keys get read and write per bucket; the documentation names no limit to a prefix. So each instance gets its own bucket and its own key, without the `owner` right.
- Garage publishes a bucket as a website through a separate address. `check_storage` cannot see that, so the operator confirms that website access is off.
- The documentation does not mention the checksums that `boto3` adds by default. `when_required` avoids the question; the trial confirms it.

**Permissions at the store.** Read, write and delete objects, limited to the prefix where the service allows it, plus listing the bucket. Without listing, services following AWS answer `403` instead of `404` for missing files, which would look like an outage.

## Risks / Trade-offs

- An outage longer than the repetitions of the worker fails an import, and the presenter has to upload again → accepted for now.
- The pause also refuses images that would have worked → at most 15 s, browsers keep what they have.
- Memory: a stored slide has at most 1600 × 1600 pixels, about 8 MB, and at most two are read at once per process.
- A second run of `copy_files` reads all files at both ends → slow, but the only proof that copies are complete.
- `django-storages` 1.14.6 does not yet name our Django and Python versions → covered by tests; `uv.lock` pins the version.
- S3-compatible services differ → name only services that were actually tried as supported.
- Credentials lie on the app server → own key per instance, limited to the own bucket.
- Database and bucket can drift apart on restore → back up the database first, then the bucket.

## Verification

`tests/test_storage.py` runs the way from upload to withdrawal against `local` and `tests/fakes3.py`, a small imitation in the test process. It can fail, hang, damage files and be public. The real import in `tests/test_import.py` uses the local store.
