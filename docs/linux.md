# Operating way A · Linux, systemd and nginx

**Reference draft for Debian 13, not yet a tried installation.** The import sandbox needs bubblewrap and user namespaces; the hardening options of the units still have to be checked with it. This way needs neither Cloudron nor container tools. The [common operating guide](betrieb.md) defines release, settings, processes, checks and rollback. The following examples show how they map to a single Linux host.

## 1. Host and release

1. Prepare your own domain with DNS, TLS certificate and automatic renewal. Make only the HTTPS proxy publicly reachable. Set up a separate service account `fedistage` that cannot be used interactively. Installation and build happen under an account separate from it.
2. Meet the tag's version requirements for Python, `uv`, Git and Make. Install system packages for nginx, SQLite with FTS5, Fontconfig, LibreOffice Impress, Poppler and approved fonts according to the release list. Check free space and the isolation of the document processes beforehand.
3. Put the checked source state from GitHub into `/opt/fedistage/releases/<tag>/`. Run the common build steps there. Create the virtual environment directly in the final release directory. The service account may read and execute program and `.venv`, but not change them.
4. `current` under `/opt/fedistage/` points to the active release. The configuration lives outside, in `/etc/fedistage/app.env`. Keep the key file under `/etc/fedistage/` readable only for administrator and service. Settings and keys survive a release change.
5. `/var/lib/fedistage` with the protected subdirectory `files/` for presentations and `/var/cache/fedistage/work` for working copies belong to the service account with mode `0700`. Serve none of these paths directly via nginx.

Excerpt from the planned environment, supplemented by the operator details according to the operating guide:

```ini
APP_ENV=production
PUBLIC_ORIGIN=https://slides.example.org
STATE_DIR=/var/lib/fedistage
TMPDIR=/var/cache/fedistage/work
ACTION_TOKEN_DIR=/run/fedistage-web
DJANGO_SECRET_KEY_FILE=/etc/fedistage/django.key
TRUSTED_PROXIES=127.0.0.1
```

To keep the presentation files in an S3-compatible store, see [the operating guide](betrieb.md#store-for-presentation-files). Put the secret next to the Django key, with the same permissions.

## 2. Processes and HTTPS

Before the first start, run `manage.py check --deploy` and the migration from the release directory. Management commands must receive the same environment and UID as the service. This works, for instance, with a systemd oneshot unit with `EnvironmentFile`, `User` and `WorkingDirectory`. Never execute foreign configuration files as shell code.

Example for `fedistage-web.service`:

```ini
[Unit]
Description=FediStage web
After=network.target

[Service]
User=fedistage
Group=fedistage
WorkingDirectory=/opt/fedistage/current
EnvironmentFile=/etc/fedistage/app.env
RuntimeDirectory=fedistage-web
RuntimeDirectoryMode=0700
ExecStart=/opt/fedistage/current/.venv/bin/gunicorn config.wsgi:application --workers 2 --threads 4 --timeout 300 --bind 127.0.0.1:8000
Restart=on-failure
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/fedistage /var/cache/fedistage/work
UMask=0077

[Install]
WantedBy=multi-user.target
```

A second unit `fedistage-import.service` uses the call `/opt/fedistage/current/.venv/bin/python manage.py run_imports` as `ExecStart`. `RuntimeDirectory` belongs only to the web unit. A cleanup command with a timer is planned but not yet present in the MVP. Unit hardening does not replace the separate isolation of the parsers. Before activation, check the units with `systemd-analyze verify`, then `daemon-reload`, enable services and timers and check status and journal.

In your own nginx HTTPS vhost with a valid certificate, a fixed `server_name`, HSTS and a separate HTTP redirect:

```nginx
client_max_body_size 105m;
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $server_name;
    proxy_set_header X-Forwarded-Proto https;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header Forwarded "";
    proxy_set_header X-Forwarded-Host "";
}
```

Reject other host names at the default vhost. Minimise access data, in particular log no callback queries. Check with `nginx -t`, reload in a controlled way. Test `/health/` from outside for `200` without redirect, then run the common acceptance.

## 3. Backup, update and rollback

- Daily, during a joint write pause, back up SQLite via the backup API or `.backup` and `/var/lib/fedistage/files/`. Check the integrity of the copy, keep configuration and keys assigned in a protected way and back up separately from the host. Exclude `/run` and temporary working copies. Test restore on an isolated host.
- For N+1, build a new directory next to N. Before switching, enable maintenance mode, stop timers and services, verify the backup. Run the migration with the interpreter **of the new release** and the existing settings. Only after success switch `current` by atomically replacing the symlink.
- Start services, run the probes from the operating contract, re-enable timers and write access. On error, activate the old target only with a matching schema, otherwise perform a joint restore. Keep the previous state until acceptance.
- Local configuration belongs outside Git. Contribute changes to the application back as a pull request, so that future versions remain installable without local source changes.
