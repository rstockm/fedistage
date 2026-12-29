# Operation from a GitHub release

**For the later public pilot.** This guide for experienced server admins describes the target state. The MVP app runs locally ([development](entwicklung.md)), there is no released release yet.

> **Not yet present in the MVP:** `check_import`, `cleanup`, `set_moderator`, `TRUSTED_PROXIES`, `SITE_NAME`, `DEFAULT_LANGUAGE`, contact, privacy and rules pages, moderation, `deploy/`, Cloudron build files, CI. The app clears expired tokens itself on the next save. These points must be resolved before public operation. For the [MVP demonstration](projektplan.md), local start and approved test peers are enough.

The source state is the same for all operators. This document describes what any environment must provide. The first two guides show the mapping to [Linux with systemd and nginx](linux.md) and [Cloudron with CLI](cloudron.md). Anyone using a different process manager can take over the same commands, settings and test cases.

## 1. What GitHub delivers

| Part of a published tag | What it makes reproducible |
|---|---|
| Python project, templates, translations, frontend sources, schema and data migrations | The same feature scope from first start to update. |
| `pyproject.toml`, `uv.lock`, pinned tool versions, system package list, `Makefile` | Common checks and build with public sources. |
| `.env.example`, configuration reference, sample configurations in `deploy/`, Cloudron build files | No private templates, secret project packages or manually patched sources. |
| Tests, generator for synthetic talks, GitHub Actions, inventory generator, licenses and NOTICE | The same acceptance and verifiable redistribution. |
| README, operating guides, changelog, OpenSpec and ADRs | Installation, update, migration, backup and rollback. |

`main` is the development state. A release carries an immutable SemVer tag `vX.Y.Z`. It states commit ID, minimum starting version and intermediate updates, versions of the tested tools, new configuration values, effects on data, downtime, rollback path and known limits. Security fixes are published here too. Operators choose the timing. No automatic fetching of executable code by the running app.

### Select and check the source

`REPO_URL`, `TAG` and `RELEASE_COMMIT` will in future be given in the README or release. Pre-check in a separate working area without production access. Stop on an error.

```sh
git clone "$REPO_URL" fedistage
cd fedistage
git fetch origin --tags
git switch --detach "$TAG"
test "$(git rev-parse HEAD)" = "$RELEASE_COMMIT"
test -z "$(git status --porcelain)"
make check
test -z "$(git status --porcelain)"
git worktree add --detach "../source-$TAG" "$RELEASE_COMMIT"
```

For an update, repeat in the original clone from `git fetch` onwards with the new tag and commit. Use the fresh working tree `source-$TAG` as the source. Do not write local settings into the source tree. Forks can track the shared repo as `upstream`. For normal operation one clone is enough.

## 2. Common application package

- Python 3.13, `uv`, SQLite with FTS5, a current supported Linux runtime with isolatable subprocesses. Node is not needed. The version files of the respective release set the patch levels.
- Common build steps: `uv sync --frozen --no-dev`, `msgfmt` for `locale/`, `.venv/bin/python manage.py collectstatic --noinput`. Only static application assets go into the delivery path. The build needs no production keys or connection to the operational database.
- System programs: `sqlite3`, LibreOffice Impress in headless mode, Poppler tools, bubblewrap and `prlimit` (with user namespaces), gettext, Fontconfig and documented free fonts. The import self-test checks access restrictions, resource limits and fonts. Without a passed isolation test the affected parser stays off.
- The built program stays read-only in operation. Web and import use the same released version and the shared local state. SQLite also holds the import jobs. The home services handle federation.

## 3. Settings per installation

| Key | Meaning and check |
|---|---|
| `APP_ENV` | `development`, `test` or `production`, set explicitly. Production enforces `DEBUG=False` and disables demo login and test data seeding. |
| `PUBLIC_ORIGIN` | Own permanent HTTPS origin without path, query or credentials. Source for links, cards, allowed hosts, CSRF and OAuth callbacks. |
| `STATE_DIR` | Protected local directory with `db.sqlite3`, uploads waiting for the import and, with the local store, `files/` for originals and images. Delivery always via the app's permission check. |
| `FILES_STORAGE` | Store for presentation files: `local` (default) or `s3`, see [below](#store-for-presentation-files). |
| `TMPDIR` | Private working area, separated per job. Move only checked results to `files/` via a private intermediate step on the target file system. |
| `ACTION_TOKEN_DIR` | Exclusively for the web workers: shared, protected volatile directory outside `STATE_DIR`, parser area and backups. Required for direct home actions. |
| `DJANGO_SECRET_KEY_FILE` | Django key readable only by authorised processes. In the MVP the OAuth client data is stored unencrypted in SQLite; protect database and backups accordingly. Generate once per installation, keep on update and back up protected. |
| `TRUSTED_PROXIES` | Exact addresses or networks of one's own ingress proxies. No blanket approval. Internal probe with an allowed host name. |
| `SITE_NAME`, `DEFAULT_LANGUAGE` | Local name and default interface (`en`, alternatively `de`). The language of a talk is independent of this. |
| `CONTACT_URL`, `PRIVACY_URL`, `RULES_URL` | Public contact, privacy and rules pages per operator. Prerequisite before enabling real accounts. |

Mandatory values are validated at startup. If a key is missing for an existing data store, the start stops. The first visitor gets no special rights. Keep the [action permissions](adr/0006-beteiligung.md) protected only briefly. If this is not possible on a target system, link to the original.

Until acceptance, use only synthetic data and approved test targets. `APP_ENV=test` allows the disposable sample data set. Demo authentication must not be active on any publicly accessible service.

### Store for presentation files

By default the files are in `STATE_DIR/files/`. Alternatively they go to a service with an S3-compatible API ([ADR-0014](adr/0014-speicher-backends.md)). Database, keys and waiting uploads always stay local. **Tested so far only against imitations; the trial with [Garage](https://garagehq.deuxfleurs.fr/) is pending.**

| Key | Meaning |
|---|---|
| `S3_ENDPOINT_URL` | Address of the service without bucket; `https` mandatory in production. |
| `S3_REGION` | Region as configured at the service, often `garage` for Garage. |
| `S3_BUCKET`, `S3_PREFIX` | Existing private bucket, optional prefix for all names. |
| `S3_ADDRESSING_STYLE` | `path` (default) or `virtual`. |
| `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY_FILE` | Credentials; the secret is in a file readable only by the service. |

The packages for this are optional: build with `uv sync --frozen --no-dev --extra s3`. The app does not start with incomplete settings.

- **At the service:** one bucket and one key per instance, with the right to read, write, delete and list, not more. No public access. Garage publishes buckets through a separate website address, which `check_storage` cannot see; make sure that it is off. Where possible, let the service remove incomplete multipart uploads.
- **Privacy:** whoever operates the store can read all files, including drafts and originals. Name this in the privacy notice.
- **Outage:** text pages and conversation stay available, images answer `503`. New uploads are accepted, their import ends as failed. Monitor the store separately; `/health/` does not check it.

**Move an existing installation** without stopping it:

1. Back up. Set the `S3_…` values, leave `FILES_STORAGE=local`, restart. Run `check_storage --store s3`.
2. Run `copy_files --from local --to s3` until it reports nothing missing.
3. Set `FILES_STORAGE=s3`, restart, run the same `copy_files` command once more. It fetches what was imported since step 2; until then these images are missing.
4. Check a published slide, a draft and a new upload. Keep the local files until the backup of the bucket has been tried.

The way back is the same with `--from s3 --to local`.

## 4. Processes and interfaces

Commands use Python and Gunicorn from the built virtual environment in the release directory. The operating system injects the settings. There is no platform switch in the business code.

| Task | Planned call | Contract |
|---|---|---|
| Pre-check | `python manage.py check --deploy` and `python manage.py check_import` | Check settings, runtime, FTS5, fonts and parser isolation. Assess warnings individually. |
| Migration | `python manage.py migrate --noinput` | Exactly once before releasing the new processes, repeatable. |
| Web | `gunicorn config.wsgi:application --workers 2 --threads 4 --timeout 300 --bind HOST:PORT` | Reachable only behind one's own proxy; the operator sets the bind address. Threads keep text pages available while images or uploads are slow. |
| Import | `python manage.py run_imports` | One serial process, global lock. Start budget per isolated parser group: 1 GiB RAM and 180 seconds. Mark interrupted imports and restart deliberately. |
| Check of the store | `python manage.py check_storage [--store s3]` | Writes, reads and deletes a test file; for S3 also checks that it cannot be read without credentials. |
| Move of the store | `python manage.py copy_files --from local --to s3` | Copies and compares; deletes nothing at the source; repeatable, also while the app is running. |
| Cleanup | `python manage.py cleanup` | Hourly, exclusive, except during the backup window; clean up expired procedures and temporary data. |
| Roles | `python manage.py set_moderator ACCOUNT_ID` | Explicit logged operating job, only for strongly confirmed local accounts. |
| Check | `GET /health/` | `200` after a successful start with a readable migrated database and accessible file directory, otherwise `503`; without sensitive details or network calls. Monitor import and space separately. |

All long-running processes run unprivileged. `SIGTERM` stops accepting new work and leaves a job that is clearly resumable or failed. Logs on stdout/stderr contain time, correlation ID, status, duration and relevant quantities. Keep file contents, suggestions, search texts, sessions, tokens, codes, signatures and OAuth parameters out, also out of proxy logs. Report errors in jobs, locks, backups and process restarts visibly.

Enforce HTTPS at the upstream proxy, control host and forwarded headers, no direct public connection to the app port. Secure cookies and HSTS. Initial values: at most 105 MiB request size for a 100 MiB file and form part, 300 visible slides. The app checks the limits as well. Measure storage for originals, derivatives, working copies and backups before release.

### Import an archive of earlier talks

`import_archive` brings talks from another platform into one account that has already signed in here. It sends nothing to other services.

```sh
python manage.py import_archive ARCHIVE --owner name@domain --dry-run   # check only
python manage.py import_archive ARCHIVE --owner name@domain             # private drafts
python manage.py import_archive ARCHIVE --owner name@domain --publish   # publish the drafts
```

- `--publish` replaces the owner's confirmation of rights. Use it only with their explicit consent.
- `--only ID …` limits the run. Running the command again is safe: finished talks are skipped, changes by the owner stay, failed ones are tried again.
- Do not run it twice at the same time, and do not restart `run_imports` meanwhile. Check the free space first: every slide is stored as image and link card.

The directory holds `manifest.json` and `pdf/<id>.pdf`. The manifest has `format` (`slideshare-archive/1`), `collected_at` and `talks`, each with:

| Field | Meaning |
|---|---|
| `id`, `url`, `title`, `language` | digits, https address of the origin, up to 200 characters, `de` or `en` |
| `talk_date`, `talk_date_confidence` | `2009`, `2009-03` or `2009-03-25`; `certain`, `likely` (listed for checking) or `upload` (only the upload is known, so the date stays empty) |
| `event`, `description`, `tags` | text or empty, `tags` as a list |
| `uploaded_at`, `stats` | time with zone; `views`, `likes`, `downloads` |
| `pdf` | `sha256` of the file |

Other fields, such as generated descriptions in `ai_description`, are ignored.

## 5. Release and update

1. Check release notes, permitted version jump, configuration and schema changes. Record starting version, commit and rollback path. Separate approval per operator and action.
2. Check the fresh source state, prepare the new build separately. Before migration set up the write pause described below and check a joint backup. On first start use an empty database.
3. Run the migration with the new package and start processes. On error do not open for write access. A repeated start must not trigger double seeding or key rotation.
4. Check health, CSS, profile, login, import, search, known slide, card, image post, comment and logout on the approved test target. After the first installation, prove backup and restore with sample data.
5. On failure, restart the previous version only with a compatible schema. Otherwise restore application and associated data from the backup in isolation and check. Only then switch back. Reconcile changes and deletions made since the backup before reopening.
6. Log version, commit, migration state, result, backup reference and inventory per installation. Only anonymised results in GitHub.

### Joint backup and isolated restore

**Target values:** at most 24 hours of data loss, restart within four hours. Define retention and deletion before the pilot. Back up at least daily, encrypted and independent of the app server. Check a restore quarterly and before risky migrations.

1. Pause write access, import and cleanup. Back up SQLite, `files/`, configuration and keys together. Exclude working copies and time-limited action permissions. With an S3 store, back up the database first and the bucket afterwards, as the bucket is not part of a server or platform backup.
2. Isolate the copy from the network before the first start. Restore with the matching version. Check database, files, quote v1/17 and search hit v2/18. The database contains the references to the conversation; the posts themselves stay with their home services.
3. Discard old sessions, reconcile later blocks, withdrawals and deletions before reopening. Document duration and result. A test copy must not contact real services.

## 6. The same checks for both ways

- **Independence:** Two operators install release N under different domains. B on Linux works while A on Cloudron is unreachable, updates to N+1 and keeps profile, conversation reference, v1/17, keys and settings. A stays on N. Then update A as well. Own slide links and OAuth callbacks must each belong to the own origin.
- **Load probe:** Start budget 2 GiB RAM per instance, two web workers and one import process. Check player and search under parallel access and during an import. Log CPU, RAM peak, disk usage, response times and SQLite lock errors.
- **Interoperability:** Check the [demonstration](ux/fediverse.md) with approved peers. If the home server stays unreachable, one's own slides and search must remain available.
- **Reproducibility:** Check the test talk in all three formats. An operator must be able to carry out the installation with public sources, own resources and own configuration without private documents.
- **Inventory:** CI generates and validates CycloneDX for source state, lockfiles and bundled assets. Per way of operation additionally inventory the actual system components, converters, fonts, base image if applicable and transitive dependencies. Pin the generator, regenerate on component changes, check license/NOTICE/source obligations and security findings. Assign inventory and known gaps to commit and build. The [pitch inventory](../40C3/Material/Folien.cdx.xml) covers only the talk material.
