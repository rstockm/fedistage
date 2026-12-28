# Interne Schnittstellen (MVP)

Kurzvertrag zwischen den Modulen. Datenmodell: `apps/talks/models.py`, Dateilage: `apps/talks/storage.py`,
Freigabe: `apps/talks/publishing.py`, Suche: `apps/talks/search.py`, Einstellungen: `config/settings.py`.

## Import (`apps/talks/importer.py`)

- `run_pending() -> bool`: ältesten Auftrag `queued` per bedingtem Update auf `processing` setzen und verarbeiten; `False`, wenn keiner wartet.
- `process_version(version)`: liest `storage.source_path(version)`, erzeugt `Slide`-Zeilen, `image_path` und `card_path` je Folie; Zustand `ready` oder `failed` mit deutschem, für Nutzer verständlichem `error`.
- Kommandos: `run_imports [--once]`, `demo`.

## Fediverse (`apps/fedi/`)

`api.py`, `oauth.py`, `tokens.py`, `conversation.py`, `http.py`. Alle Netzfehler als `apps.fedi.errors.FediError(message)`.

- `oauth.parse_account(text) -> Account(username, domain)`: `@a@b.example`, `a@b.example`, `https://b.example/@a`, `/users/a`.
- `oauth.discover(account) -> Home(base, acct, actor_url)`: WebFinger; `base` ist die Origin des Heimdienstes, `acct` ist `name@domain`.
- `oauth.start(home, scopes: list[str]) -> (authorize_url, pending: dict)`: App bei Bedarf registrieren (`OAuthClient`), PKCE S256, `state`. `pending` ist JSON-serialisierbar und gehört in die Sitzung.
- `oauth.finish(pending, code, state) -> Grant(token, scopes, identity)`: Code tauschen, Identität per `verify_credentials` gegen `pending` prüfen. `identity = {"acct", "url", "base", "name"}`, mit Profilbild zusätzlich `"avatar"` (Adresse beim Heimdienst). `GET /konto/avatar/` reicht nur das eigene Bild durch (`apps/talks/avatar.py`), ohne Speicherung.
- `oauth.revoke(base, token)`: bestmöglich.
- Scope-Namen: `profile` (Fallback `read:accounts`), `read:search`, `write:favourites`, `write:statuses`, `write:media`.
- `tokens.store(token, scopes, base) -> key`, `tokens.load(key) -> (token, scopes) | None`: Dateien mit Modus 0600 in `ACTION_TOKEN_DIR`. Ablauf `ACTION_TOKEN_SECONDS` (wie die Sitzung, 400 Tage) ab letzter Nutzung; `load` verlängert.
- `tokens.revoke(key, keep=None)`: lokal löschen und beim Heimserver widerrufen. `tokens.delete(key)`: nur lokal, für abgelehnte Tokens (HTTP 401).
- `api.resolve(base, token, uri) -> str` (lokale ID), `api.favourite(base, token, id, on: bool)`, `api.boost(base, token, id, on: bool)`,
  `api.post(base, token, text, *, reply_to=None, media_ids=(), language=None, idempotency_key=None) -> Post`,
  `api.upload_image(base, token, path, description) -> media_id`. Sichtbarkeit immer `public`.
- `conversation.load(base, status_id) -> Conversation(root: Post, replies: list[Post])`: anonym, nur `visibility == "public"`,
  jede URI einmal, `replies` in Baumreihenfolge mit `depth` (direkte Antwort = 1) und `parent_uri`/`parent_acct`.
  Likes und Boosts der Antworten werden **beim Server des jeweiligen Beitrags** abgefragt (URI prüfen, 60 s Cache,
  begrenzt und parallel); nicht ermittelbar = `None`.
- `Post`: Dataclass mit `id, uri, url, acct, name, author_url, text` (Klartext, kein HTML), `spoiler, created_at (datetime),
  favourites, boosts (int | None), depth, parent_uri, parent_acct, image_alt`.

## Testgegenstelle (`tests/fakemasto.py`)

`FakeFediverse()` startet mehrere Mastodon-ähnliche Server auf `127.0.0.1` (je ein Port) mit WebFinger, OAuth (PKCE; `/oauth/authorize`
leitet ohne Rückfrage für das hinterlegte Konto zurück), Status-, Such-, Medien- und Kontext-API. Nur mit `FEDI_ALLOW_LOOPBACK`
sind `http://127.0.0.1:port`-Ziele zulässig; Handles dafür lauten `name@127.0.0.1:port`.
