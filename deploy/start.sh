#!/bin/bash
# Prepare directories (as root), then migrate and start web and import unprivileged.
set -eu

mkdir -p /app/data /run/fedistage/tokens
chown -R fedistage:fedistage /app/data /run/fedistage
chmod 700 /app/data /run/fedistage/tokens

export APP_ENV=production
export SANDBOX=landlock  # Cloudron forbids user namespaces, so bubblewrap cannot run
export PUBLIC_ORIGIN="${PUBLIC_ORIGIN:-$CLOUDRON_APP_ORIGIN}"
export STATE_DIR=/app/data
export ACTION_TOKEN_DIR=/run/fedistage/tokens
export DJANGO_SECRET_KEY_FILE=/app/data/.secret_key
export HOME=/tmp

app=(setpriv --reuid=fedistage --regid=fedistage --clear-groups --inh-caps=-all)
python=/app/.venv/bin/python
cd /app/code

if [ ! -s "$DJANGO_SECRET_KEY_FILE" ]; then
    "${app[@]}" $python -c 'import os, secrets
fd = os.open("/app/data/.secret_key", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, secrets.token_urlsafe(64).encode())'
fi
"${app[@]}" $python manage.py migrate --noinput

"${app[@]}" $python manage.py run_imports &
# Access log without query strings, which carry OAuth codes and search terms, and without personal links.
"${app[@]}" /app/.venv/bin/gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 --workers 2 --threads 4 --timeout 300 \
    --logger-class config.accesslog.AccessLogger --access-logfile - --access-logformat '%(t)s %(m)s %(U)s %(s)s %(L)ss' &

# If one of the two stops, stop the container so that the platform restarts both.
trap 'kill $(jobs -p) 2>/dev/null || true; wait; exit 0' TERM INT
status=0
wait -n || status=$?
kill $(jobs -p) 2>/dev/null || true
wait
exit $((status == 0 ? 1 : status))
