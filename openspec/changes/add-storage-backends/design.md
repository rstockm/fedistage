# Design

## Context

`apps/talks/storage.py` returns `Path` objects below `FILES_DIR`. Importer, views, `demo` and `api.upload_image` open, list and create these paths directly. Web and import worker share `STATE_DIR` because of SQLite.

Affected ADRs: [0014](../../../docs/adr/0014-speicher-backends.md) (this decision), [0009](../../../docs/adr/0009-lokale-dateien.md) (local files), [0004](../../../docs/adr/0004-dokumentimport.md) (sandbox, unchanged), [0008](../../../docs/adr/0008-betriebswege.md) (same app on all ways of operation).

## Goals / Non-Goals

**Goals:** one code path for both stores, unchanged local layout, visible errors.

**Non-Goals:** an own storage abstraction, asynchronous uploads, a cache of S3 files on the app server.

## Decisions

**Django's storage API.** `STORAGES` gets an entry `presentations`; `apps/talks/storage.py` is the only module that uses it. It hands out names such as `<talk>/<version>/slide-001.png` instead of paths, plus functions to read, save and delete. `local` uses `FileSystemStorage` with `allow_overwrite` and the present modes (directories 0700, files 0600).

**Settings.**

| Key | Meaning |
| --- | --- |
| `FILES_STORAGE` | `local` (default) or `s3` |
| `S3_ENDPOINT_URL` | Address of the service; `https` mandatory in production |
| `S3_REGION`, `S3_BUCKET` | Region and existing private bucket |
| `S3_PREFIX` | Optional key prefix, so that instances can share a bucket |
| `S3_ADDRESSING_STYLE` | `path` (default) or `virtual` |
| `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY_FILE` | Credentials; the secret comes from a protected file |

With `s3`, a missing or unknown value stops the start. The app does not fall back to other AWS credentials on the host. Endpoint and credentials come only from the operator, so the SSRF protection for foreign addresses in `apps/fedi/http.py` does not apply here.

**Connection.** Checksums `when_required`, signature version 4, connect timeout 5 s, read timeout 20 s, two attempts. The defaults of 60 s each would block a web thread for minutes. Errors of the S3 library are translated into one `StorageUnavailable` in `storage.py`; other modules do not know the library.

**Upload.** Django already holds large uploads in a temporary file. The version stays `processing` until the file is completely stored, then becomes `queued`. If saving fails, the version is deleted, and a talk created for it as well. Today such a version stays in `processing` until the worker restarts.

**Import.** The worker copies the original into the private working directory and checks and renders it there. Each finished slide is saved as image, card and thumbnail. A repeated import overwrites the same names. On failure the worker deletes the names up to the known number of slides, without listing the bucket. If the store is unreachable, the import ends as `failed` with its own message.

**Progress.** Counting cards would mean one listing of the bucket per status request. Instead the worker writes finished and expected slides to a small file in `STATE_DIR/progress/` and removes it at the end. No database field, therefore no migration.

**Thumbnails.** They are created during import. For older versions they are still made on first request. The local store must keep replacing the file atomically, so that parallel requests never see half a file.

**Delivery.** Visibility check first, then `ETag`, then the store. The app reads the image completely before it starts the response; an outage therefore becomes a clean `503` with `Cache-Control: no-store` and not a truncated image. A missing file is `404`.

**Image post.** `api.upload_image` takes file name and content instead of a path.

**Health.** `/health/` keeps checking only database and local directory. The [contract](../../../docs/betrieb.md) excludes network calls, and restarting the app does not repair a store.

**`check_storage`.** Writes, reads and deletes a random test file. With `s3` it also requests the file without credentials and fails if it is readable. It never prints credentials.

**`copy_files --from local --to s3`** (and back). It takes the names from the database, skips files that exist with the same size, reads back each copy and compares SHA-256. It deletes nothing at the source and ends with an error status if a file is missing. Procedure: stop web and import, back up, copy, change the setting, `check_storage`, start. Way back: the same in reverse.

**Garage as the first service.** According to its [compatibility list](https://garagehq.deuxfleurs.fr/documentation/reference-manual/s3-compatibility/), Garage offers path-style addresses, signature version 4, multipart uploads and `ListObjectsV2`. It has no ACLs, no bucket policies and no object versions. Consequences:

- The app sends no ACL. Region is the value configured on the server, usually `garage`.
- Keys get read and write per bucket; the documentation names no limit to a prefix. So each instance gets its own bucket and its own key, without the `owner` right.
- Garage publishes a bucket as a website through a separate address. `check_storage` cannot see that, so the operator confirms that website access is off.
- The documentation does not mention the checksums that `boto3` adds by default. `when_required` avoids the question; the trial confirms it.

**Permissions at the store.** Read, write and delete objects, limited to the prefix where the service allows it, plus listing the bucket. Without listing, services following AWS answer `403` instead of `404` for missing files, which would look like an outage.

## Risks / Trade-offs

- Slow store blocks web threads (2 workers, 4 threads each) → short timeouts, `304` without access, measurement before acceptance.
- Memory: a slide image may have up to 30 MB, read completely → at most eight at once, within the 2 GiB budget; measure.
- `django-storages` does not yet name our Django and Python versions → covered by tests; `uv.lock` pins the version.
- S3-compatible services differ → name only services that were actually tried as supported.
- Credentials lie on the app server → own key per instance, limited to the own bucket.
- Database and bucket can drift apart on restore → back up the database first, then the bucket.

## Verification

The test suite runs storage tests against `local` and an S3 imitation in the test process, without network or containers. Whether `moto` becomes a development dependency for this or a small imitation like `tests/fakemasto.py` is enough is decided in #10 together with the other dependencies.
