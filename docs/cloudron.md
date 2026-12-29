# Operating way B · Cloudron CLI with server build

**Our intended way of operation for the pilot after the MVP demonstration.** The command forms for installation, status, backup and update have been checked against the help of Cloudron CLI 9.0.3. An installable package and the practical operational probe are still pending. 

**As of 29 December 2026:** version 0.2.19 (import of earlier talks) runs as a test instance on <https://fedistage.wolkenbar.de>, installed with `cloudron install` directly from the local working directory (still without a Git tag). The package consists of `Dockerfile`, `CloudronManifest.json`, `.dockerignore` and `deploy/start.sh`; `start.sh` supervises web and import and terminates the container if one fails. Cloudron forbids user namespaces, so the import uses `SANDBOX=landlock` ([ADR-0004](adr/0004-dokumentimport.md)). PDF, PPTX and ODP were processed on the server, the backup during earlier updates succeeded. The updates to 0.2.2, 0.2.7 and 0.2.9 to 0.2.19 ran without a backup (`--no-backup`) because there was not enough space on the backup target; before the migration in 0.2.17 the database was copied inside the app. Restore has not been tried. The following sections additionally describe the target state (including release tags, scheduler, supervisor), which is not yet implemented.

Update: raise the version in the manifest, `make check`, then `cloudron update --app fedistage.wolkenbar.de`.

 The [common settings, release and check steps](betrieb.md) apply.

## 1. Mapping of the common package

The CLI transfers the fresh source state from GitHub. Cloudron executes the build instructions on the server. Neither local Docker commands nor a registry are needed.

| Cloudron-specific part in the repo | Task |
|---|---|
| `CloudronManifest.json` | Manifest v2, stable app ID, release SemVer without `v`, `httpPort: 8000`, `healthCheckPath: /health/`, initially `memoryLimit: 2147483648`, `localstorage` and scheduler. No forced SSO. |
| `Dockerfile` | Base images by digest, common build, system programs including `sqlite3`, supervisor and unprivileged service account. |
| `.dockerignore` | Exclude `.git`, `.env`, local data, caches, virtual environments and `40C3/`. Include manifest, build instructions, licenses and runtime sources. |
| `start.sh` and `deploy/cloudron/` | Map platform values to the common settings, set up directories, one-time key provisioning, check, migration, process supervision and signal forwarding. |

`STATE_DIR=/app/data`, protected presentation files under `/app/data/files/`, `TMPDIR` in a private subdirectory of `/tmp`. Runtime configuration and a volatile, private `ACTION_TOKEN_DIR` under `/run`. Provide keys per instance, protected, under `/app/data`. `localstorage.sqlite.paths` names `/app/data/db.sqlite3` and every additionally introduced SQLite file. The 2 GiB are a RAM budget. Measure the space for presentations and backups separately.

`APP_ENV=production` for regular operation. Check own `PUBLIC_ORIGIN` against the configured app domain. Configure only the actual platform proxy as trusted. The app listens internally on `0.0.0.0:8000`. TLS terminates at the proxy. Internal HTTP health check without forced HTTPS redirect and with controlled host check. Assess any Django warning about TLS termination separately.

The start script may briefly run privileged for file permissions. Migration, web and import run unprivileged. `exec` hands control to the process supervision, which monitors both services and forwards signals. The scheduler runs the common cleanup command with the same configuration. A new CLI exec session inherits no values that are only exported in the start script.

## 2. Installation

Prerequisites are an own Cloudron with custom app rights, a free domain and the Cloudron CLI (`npm install -g cloudron`, note the version checked at release time). If the global binary link is missing, replace `cloudron` in every command with `node "$(npm root -g)/cloudron/bin/cloudron"`. Example:

```sh
node "$(npm root -g)/cloudron/bin/cloudron" status --app slides.example.org
```

After pre-check and explicit approval, in the clean working tree of the tag, with your own domains:

```sh
cloudron login my.example.org
cloudron install --location slides.example.org --env PUBLIC_ORIGIN=https://slides.example.org
cloudron status --app slides.example.org
curl --fail --silent --show-error https://slides.example.org/health/
```

Configure operator details from the operating contract, for the page footer:

```sh
cloudron env set --app slides.example.org IMPRINT_URL=https://example.org/impressum PRIVACY_URL=https://example.org/datenschutz
```

Presentation files can go to an S3-compatible store instead of `/app/data/files/`; the [operating guide](betrieb.md#store-for-presentation-files) describes settings and move. **Not yet tried on Cloudron.** The secret goes to a file in `/app/data`, which is part of the platform backup like the Django key; the bucket is not. Setting values restarts the app. Management commands run through `deploy/manage.sh`, because an exec session does not know the values exported by `start.sh`:

```sh
cloudron push --app slides.example.org ./s3-secret /app/data/.s3_secret_key
cloudron env set --app slides.example.org S3_ENDPOINT_URL=https://s3.example.org S3_REGION=garage S3_BUCKET=slides S3_ACCESS_KEY_ID=GK… S3_SECRET_ACCESS_KEY_FILE=/app/data/.s3_secret_key
cloudron exec --app slides.example.org -- /app/code/deploy/manage.sh check_storage --store s3
cloudron exec --app slides.example.org -- /app/code/deploy/manage.sh copy_files --from local --to s3
cloudron env set --app slides.example.org FILES_STORAGE=s3
cloudron exec --app slides.example.org -- /app/code/deploy/manage.sh copy_files --from local --to s3
```

Then check `200` without redirect, CSS and core functions. Only a successful backup run including SQLite, `/app/data/files/`, keys and associated configuration, plus an isolated restore probe, complete the operational check. If necessary settings are missing, fix the cause and check again.

## 3. Update and rollback

After selecting the new GitHub release, repeat the pre-check, document changes and rollback. Before the backup, pause write access, import and cleanup. In the fresh working tree of the new tag:

```sh
cloudron status --app slides.example.org
cloudron backup create --app slides.example.org
```

Verify that the backup succeeded. Then run the approved update on the same target:

```sh
cloudron update --app slides.example.org
cloudron status --app slides.example.org
curl --fail --silent --show-error https://slides.example.org/health/
```

Cloudron builds again from the source state. No skipping the integrated backup. Keep settings and app identity, check data migration and the common functional probe. On failure, restore the last working state with a matching schema or matching Cloudron backup and check in isolation. The inventory must cover the actual server build including system components.
