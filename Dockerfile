# FediStage as a Cloudron custom app (server build). Base image pinned by digest.
FROM python:3.13-slim@sha256:9d2e5553305c7c7b0097999bb17187c69b921ccd6bc9d40e4bb5ebe652c00285

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        util-linux libseccomp2 sqlite3 gettext poppler-utils libreoffice-impress \
        fontconfig fonts-liberation fonts-crosextra-carlito fonts-crosextra-caladea fonts-dejavu \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --uid 1000 --user-group --no-create-home --shell /usr/sbin/nologin fedistage

WORKDIR /app/code
ENV UV_PROJECT_ENVIRONMENT=/app/.venv UV_COMPILE_BYTECODE=1 PYTHONUNBUFFERED=1

RUN python -m pip install --no-cache-dir "uv==0.8.22"
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra s3 --no-install-project

COPY manage.py LICENSE ./
COPY apps ./apps
COPY config ./config
COPY templates ./templates
COPY static ./static
COPY locale ./locale
COPY deploy ./deploy

RUN msgfmt -o locale/en/LC_MESSAGES/django.mo locale/en/LC_MESSAGES/django.po \
    && STATE_DIR=/tmp/build ACTION_TOKEN_DIR=/tmp/build/tokens /app/.venv/bin/python manage.py collectstatic --noinput \
    && rm -rf /tmp/build

EXPOSE 8000
CMD ["/app/code/deploy/start.sh"]
