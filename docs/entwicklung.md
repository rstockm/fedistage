# Development

## Prerequisites

- Python >= 3.13 (managed via uv)
- uv
- LibreOffice Impress
- poppler-utils
- bubblewrap
- util-linux (prlimit)
- gettext (msgfmt)
- Liberation fonts

## Commands

| Command | Purpose |
| --- | --- |
| `make setup` | Syncs dependencies (`uv sync`), runs migrations and compiles the locale files with `msgfmt`. |
| `make demo` | Runs `setup` and creates demo data via `manage.py demo`; uses no network and refuses `APP_ENV=production`. |
| `make dev` | Runs `setup` and starts import worker and development server (Ctrl-C stops both). |
| `make smoke` | Plays through the story in the browser (system Chromium, real import, simulated Fediverse servers, port 8765). |
| `make screenshots` | The same run, renews `docs/screenshots/`. |
| `make sbom` | Generates `docs/sbom.cdx.json` from the Python environment; [system components](sbom-system.md) are maintained by hand. |
| `make check` | Checks formatting, lint, Django configuration, migrations and runs all tests in parallel (`pytest -n auto`). |

The app is then reachable at <http://localhost:8000>.

## Tests

`make check` always runs everything. Tests marked `conversion` run the real document conversion (sandbox, LibreOffice, poppler) and take most of the time. The fast subset leaves them out:

```sh
uv run pytest -n auto -m "not conversion"
```

CI runs everything on pushes to `main`. On a pull request it skips the `conversion` tests, and does not install LibreOffice and the fonts, only if no changed file can affect the import. [`.github/select-tests.sh`](../.github/select-tests.sh) lists the paths that cannot; any other path, or a failing diff, runs everything. A new test that produces slides from a document gets the `conversion` marker.

## Environment variables

| Variable | Default | Meaning |
| --- | --- | --- |
| `APP_ENV` | `development` | `production` enables production mode. |
| `STATE_DIR` | `./var` | Storage for database and files (`FILES_DIR` = `STATE_DIR/files`). |
| `ACTION_TOKEN_DIR` | `/tmp/fedistage-tokens-<uid>` | Write tokens (until logout), deliberately volatile and outside `STATE_DIR`. |
| `PUBLIC_ORIGIN` | `http://localhost:8000` | Public base URL; `https` mandatory in production. |
| `DJANGO_SECRET_KEY` | empty | Required in production. |
| `DJANGO_SECRET_KEY_FILE` | not set | File with the secret, if `DJANGO_SECRET_KEY` is empty. |
| `DEBUG` | `1` | Effective only outside production; `1` enables debug. |
| `SANDBOX` | `bwrap` | Isolation of the import; `landlock` for hosts without user namespaces (needs libseccomp). |
| `COMMENT_COUNT_CACHE_SECONDS` | `60` | How long likes and boosts per comment are cached. |
| `SOURCE_URL` | GitHub repo | “Source code” link in the page footer. Whoever operates a modified version enters its source code here (AGPL §13). |
| `IMPRINT_URL`, `PRIVACY_URL`, `ACCESSIBILITY_URL` | empty | The operator's pages for legal notice, privacy and accessibility. Without a value no link appears. |
| `HASHTAG_CACHE_SECONDS` | `300` | How long posts found under a hashtag are reused. |
| `HASHTAG_WALL_URL` | [Mastowall](https://rstockm.github.io/mastowall/) with `?server=https://mastodon.social` | Opened by a click on a hashtag; `hashtags=` is appended. Empty: the hashtag page of a Mastodon server. |
| `HASHTAG_SERVERS` | empty | Further servers (`https://…`, separated by commas) asked for posts under a talk hashtag, besides the speaker's home server. At most three servers are asked in all. |
| `FEDI_ALLOW_LOOPBACK` | not set | `1` allows loopback test servers, never in production. |

## Notes

- Without `bubblewrap`, imports are rejected.
- `make demo` needs no network and refuses `APP_ENV=production`.
