# Settings of the Cloudron package, shared by start.sh and manage.sh. Sourced, not executed.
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
