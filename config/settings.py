"""Settings come from the environment; defaults are for local development only."""

import os
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
APP_ENV = os.environ.get("APP_ENV", "development")
PRODUCTION = APP_ENV == "production"

STATE_DIR = Path(os.environ.get("STATE_DIR", BASE_DIR / "var")).resolve()
FILES_DIR = STATE_DIR / "files"
# Write tokens of visitors. Keep outside STATE_DIR so backups never contain them.
ACTION_TOKEN_DIR = Path(os.environ.get("ACTION_TOKEN_DIR", f"/tmp/fedistage-tokens-{os.getuid()}")).resolve()
for _directory in (STATE_DIR, FILES_DIR, ACTION_TOKEN_DIR):
    _directory.mkdir(parents=True, exist_ok=True, mode=0o700)

PUBLIC_ORIGIN = os.environ.get("PUBLIC_ORIGIN", "http://localhost:8000").rstrip("/")
_origin = urlparse(PUBLIC_ORIGIN)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY and os.environ.get("DJANGO_SECRET_KEY_FILE"):
    SECRET_KEY = Path(os.environ["DJANGO_SECRET_KEY_FILE"]).read_text().strip()
if not SECRET_KEY:
    if PRODUCTION:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY(_FILE) is required in production")
    SECRET_KEY = "insecure-development-key-do-not-use-in-production-0123456789"
if PRODUCTION and _origin.scheme != "https":
    raise ImproperlyConfigured("PUBLIC_ORIGIN must be an https origin in production")

DEBUG = not PRODUCTION and os.environ.get("DEBUG", "1") == "1"
ALLOWED_HOSTS = [_origin.hostname, "localhost", "127.0.0.1", "testserver"]
CSRF_TRUSTED_ORIGINS = [PUBLIC_ORIGIN]

# Footer links. The source link is the AGPL §13 offer: a modified instance points to its own code.
# The legal pages belong to the operator, so they have no default and stay hidden until set.
SOURCE_URL = os.environ.get("SOURCE_URL", "https://github.com/rstockm/fedistage")
IMPRINT_URL = os.environ.get("IMPRINT_URL", "")
PRIVACY_URL = os.environ.get("PRIVACY_URL", "")
ACCESSIBILITY_URL = os.environ.get("ACCESSIBILITY_URL", "")

# Test servers on loopback. Never possible in production.
FEDI_ALLOW_LOOPBACK = not PRODUCTION and os.environ.get("FEDI_ALLOW_LOOPBACK") == "1"
# Isolation of the document import: "bwrap", or "landlock" where user namespaces are forbidden.
SANDBOX = os.environ.get("SANDBOX", "bwrap")
# Comment likes and boosts are asked at each comment's own server; how long to reuse an answer.
COMMENT_COUNT_CACHE_SECONDS = int(os.environ.get("COMMENT_COUNT_CACHE_SECONDS", "60"))
MAX_UPLOAD_BYTES = 100 * 1024 * 1024
MAX_SLIDES = 300

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.fedi",
    "apps.talks",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "apps.talks.middleware.KeepSignedInMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.talks.middleware.SecurityHeadersMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.talks.context.common",
            ]
        },
    }
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": STATE_DIR / "db.sqlite3",
        "OPTIONS": {
            "timeout": 20,
            "transaction_mode": "IMMEDIATE",
            "init_command": "PRAGMA journal_mode=WAL",
        },
    }
}

# Presentation files (ADR-0014). FILES_STORAGE names the store in use. The S3 store is also set up
# while the local one is still in use, so that `check_storage` and `copy_files` can prepare a move.
FILES_STORAGE = os.environ.get("FILES_STORAGE", "local")
if FILES_STORAGE not in ("local", "s3"):
    raise ImproperlyConfigured("FILES_STORAGE must be local or s3")
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "local": {
        "BACKEND": "apps.talks.stores.LocalStore",
        "OPTIONS": {"location": FILES_DIR, "allow_overwrite": True},
    },
}


def _s3_store() -> dict:
    names = "S3_ENDPOINT_URL S3_REGION S3_BUCKET S3_ACCESS_KEY_ID S3_SECRET_ACCESS_KEY_FILE".split()
    values = {name: os.environ.get(name, "").strip() for name in names}
    if missing := [name for name, value in values.items() if not value]:
        raise ImproperlyConfigured("Missing for the S3 store: " + ", ".join(missing))
    endpoint = urlparse(values["S3_ENDPOINT_URL"])
    if endpoint.scheme not in (("https",) if PRODUCTION else ("https", "http")) or not endpoint.hostname:
        raise ImproperlyConfigured("S3_ENDPOINT_URL must be an https address")
    style = os.environ.get("S3_ADDRESSING_STYLE", "path")
    if style not in ("path", "virtual"):
        raise ImproperlyConfigured("S3_ADDRESSING_STYLE must be path or virtual")
    try:
        secret = Path(values["S3_SECRET_ACCESS_KEY_FILE"]).read_text().strip()
    except OSError as error:
        raise ImproperlyConfigured("S3_SECRET_ACCESS_KEY_FILE cannot be read") from error
    if not secret:
        raise ImproperlyConfigured("S3_SECRET_ACCESS_KEY_FILE is empty")
    if not (find_spec("storages") and find_spec("boto3")):
        raise ImproperlyConfigured("The S3 store needs the optional packages: uv sync --extra s3")
    return {
        "BACKEND": "apps.talks.s3_store.S3Store",
        "OPTIONS": {
            "endpoint_url": values["S3_ENDPOINT_URL"],
            "region_name": values["S3_REGION"],
            "bucket_name": values["S3_BUCKET"],
            "location": os.environ.get("S3_PREFIX", "").strip("/"),
            "addressing_style": style,
            "access_key": values["S3_ACCESS_KEY_ID"],
            "secret_key": secret,
        },
    }


if FILES_STORAGE == "s3" or os.environ.get("S3_BUCKET"):
    STORAGES["s3"] = _s3_store()

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "de"
LANGUAGES = [("de", "Deutsch"), ("en", "English")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Europe/Berlin"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
LOGIN_URL = "/login/"
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = PRODUCTION
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
# Signed in until logout: 400 days is the longest cookie browsers keep, renewed on every day of use.
SESSION_COOKIE_AGE = 400 * 24 * 3600
ACTION_TOKEN_SECONDS = SESSION_COOKIE_AGE  # since last use
SECURE_HSTS_SECONDS = 31536000 if PRODUCTION else 0
SECURE_SSL_REDIRECT = PRODUCTION
SECURE_REDIRECT_EXEMPT = [r"^health/$"]  # the platform probes over plain HTTP
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if PRODUCTION else None
SECURE_REFERRER_POLICY = "same-origin"
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
}
