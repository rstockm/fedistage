#!/bin/bash
# Run a management command in the running Cloudron app, with the settings and user of the service.
set -eu
. /app/code/deploy/env.sh
exec "${app[@]}" $python manage.py "$@"
