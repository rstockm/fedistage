"""Settings come from the environment; defaults are for local development only."""

import os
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

# How long posts under a talk hashtag are reused; deleted ones disappear after this at the latest.
HASHTAG_CACHE_SECONDS = int(os.environ.get("HASHTAG_CACHE_SECONDS", "300"))
# Wall of posts that a click on a hashtag opens; empty: the tag page of a Mastodon server.
HASHTAG_WALL_URL = os.environ.get(
    "HASHTAG_WALL_URL", "https://rstockm.github.io/mastowall/?server=https://mastodon.social"
)
# Further servers that are asked for posts under the hashtag of a talk, as https origins separated by commas.
HASHTAG_SERVERS = [
    s.strip().rstrip("/") for s in os.environ.get("HASHTAG_SERVERS", "").split(",") if s.strip()
]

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
