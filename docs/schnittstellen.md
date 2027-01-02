# Internal interfaces (MVP)

Short contract between the modules. Data model: `apps/talks/models.py`, file layout: `apps/talks/storage.py`,
release: `apps/talks/publishing.py`, search: `apps/talks/search.py`, settings: `config/settings.py`.

## Import (`apps/talks/importer.py`)

- `run_pending() -> bool`: set the oldest job `queued` to `processing` via conditional update and process it; `False` if none is waiting.
- `process_version(version)`: reads `storage.source_path(version)`, creates `Slide` rows, `image_path` and `card_path` per slide; state `ready` or `failed` with a German, user-understandable `error`.
- `storage.import_progress(version) -> (done, total) | None`: progress from the file `total` and the link cards written so far; `None` while the number of slides is unknown (queue, office conversion). `draft-status` returns it as `done` and `total` during `processing`.
- Commands: `run_imports [--once]`, `demo`, `import_archive` ([archive of earlier talks](betrieb.md#import-an-archive-of-earlier-talks)).

## Date and details of a talk

- `dates.parse(year, month, day) -> str`: check the form fields, return `2009`, `2009-03`, `2009-03-25` or empty; `InvalidDate` with a German message. `dates.label(value)` writes it out in the page language.
- `licenses.ALL`, `licenses.BY_KEY`: the licenses a speaker can choose; `Version.license` stores the key, `Version.terms` is the entry or `None`. Changed after publication only through `publishing.correct`. Publishing from the draft needs one; `publishing.publish` itself does not check, for the archive import.
- `publishing.save_details(talk, date, event, description, tags, hashtag=None)`: the only place that changes them; valid for all versions.
- `Talk.when`: shown date; `uploaded` is true if only the upload is known (`Origin.published_at`, otherwise publication).

## Co-speakers ([ADR-0021](adr/0021-co-speakers.md))

- `Speaker`: name, verified `acct` or empty, state. `Talk.co_speakers` lists those who may be named (`agreed`, `vouched`). Rights stay with `Talk.owner`.
- Change them only through `publishing.add_speaker`, `remove_speaker`, `vouch` and `answer`; these renew the search index. `publish` raises `ConsentMissing` while somebody is open or declined.
- `access.given_by(acct) -> Q`: talks uploaded by or linked with an account.
- `GET|POST /mitvortragend/<uuid>/`: the personal link, no sign-in needed; `answer` is `link` (with the shown `acct`), `name` or `decline`. A linked account is needed for later changes. `…/bild/<n>.png`: preview before the first publication.
- Draft and Manage: `speaker_name` adds, `speaker_vouch` and `speaker_remove` take an ID.

## Deletion and administration

- `publishing.delete_talk` is the only way to delete a talk: search rows, database rows, files and vector requests. It keeps the address of an imported talk in `DeletedOrigin`.
- `/p/<uuid>/loeschen/`: author or `is_staff`. `/verwaltung/`: `is_staff` only, 404 for others. The role is set by `manage.py set_admin` ([ADR 0015](adr/0015-administration-and-deletion.md)).

## Events and hashtags (`apps/talks/events.py`, `hashtags.py`, `wikidata.py`)

- `Talk.occasion` is the shared event; `Talk.event` is always its name. Change events only through `events.update`.
- Events are edited by those with a published talk there and by `is_staff`.
- `GET /veranstaltung/<id>/`, `GET|POST /veranstaltung/<id>/bearbeiten/` (`?suche=`, `?wikidata=` ask Wikidata).
- `GET /verwaltung/veranstaltungen/`, `GET|POST /verwaltung/veranstaltungen/<id>/` (`merge` with `target`, or `delete`; both need `confirm`): administrators only, via `events.merge` and `events.delete`.
- `POST /p/<uuid>/ausblenden/`: `kind` (`post` with `uri`, `account` with `acct`), `show=1` to bring back; owner of the talk or `is_staff`.
- `apps.fedi.hashtags.load(servers, tag, since)`: public posts under a hashtag, anonymous, not stored.

## Overview, search and filters

- `GET /`: `q`, `von`, `bis`, `person`, `veranstaltung`, `schlagwort`, `sprache`, `gespraech=1`, `material=1`; `filter=1` opens the area. All apply together, unknown values are ignored. `gruppe=person|veranstaltung|schlagwort` groups the talks (`apps/talks/grouping.py`), without it by year; search results are grouped the same way. With `q`, `ansicht=folien` lists single slides (the best 50) instead of the matching talks. With the header `X-Fragment` only the results.
- `search.search(query, limit, talks)`: slide IDs; `talks` limits the search to these talk IDs. Event, description and tags are found on the first slide.

## Selection window (`apps/talks/facets.py`, `apps/talks/interactions.py`)

- `facets.build(groups, by, talk_of) -> list[Facet]`: one capsule per shown group; `number` is the place of the group on the page (jump target `#g-<number>`). Interactions of a talk = likes and downloads of its `Origin` plus the collected number. Years keep the page order, other groupings sort by interactions, then number of talks, the rest group last. Reads only `interactions.read()`, no network.
- `interactions.refresh_one() -> bool`: renew the oldest entry that is missing or older than an hour (one talk or one person per call); `False` if nothing is due. `run_imports` calls it when there is nothing else to do. A failed request keeps the last value until the next round ([ADR-0019](adr/0019-interaction-snapshot.md)).
- A talk's number: likes and boosts of the announcement, likes and boosts of the reactions to its slide pictures, and one per other reply.
- A person's picture, display name and address: anonymous `GET /api/v1/accounts/lookup?acct=<name>` at their home service (`status_base` of an announced talk, otherwise `https://<domain>`); shown through `GET /avatar/?ref=`.
- `interactions.read() -> dict`: `STATE_DIR/interactions.json`, replaced atomically; empty if missing or unreadable. Format: `{"talks": {"<talk id>": {"n": 12, "status": "<status id>", "at": <unix time>}}, "people": {"<name@domain>": {"avatar": "<address or empty>", "name": "<display name or empty>", "url": "<profile page or empty>", "fallback": "<name if the service tells none>", "at": <unix time>}}}`. A changed `status` makes the entry due at once.
- `interactions.person(acct) -> dict`: the entry of one account, kept in memory until the file changes. If the service does not answer the lookup, the name is the one from signing in (`User.first_name`) or the one on the talk.
- `{% load accounts %}{% account acct %}`: the one way to show an account on a page. The link leads to the profile; `static/app.js` opens the account panel from its `data-` attributes.

## Videos (`apps/talks/videos.py`)

- `recognize(link) -> Source | None`: platform, player and description address, from the link alone.
- `refresh_one() -> bool`: the worker asks about one accepted video of a whole talk and keeps title and picture in `STATE_DIR/videos/`; failures are retried after an hour. `preview(offer)` only reads that.
- `GET /vorschlag/<id>/vorschau/`: the kept picture. The player page adds `frame-src` for the platforms of its videos.

## Fediverse (`apps/fedi/`)

`api.py`, `oauth.py`, `tokens.py`, `conversation.py`, `http.py`. All network errors as `apps.fedi.errors.FediError(message)`.

- `oauth.parse_account(text) -> Account(username, domain)`: `@a@b.example`, `a@b.example`, `https://b.example/@a`, `/users/a`.
- `oauth.discover(account) -> Home(base, acct, actor_url)`: WebFinger; `base` is the origin of the home service, `acct` is `name@domain`.
- `oauth.start(home, scopes: list[str]) -> (authorize_url, pending: dict)`: register the app if needed (`OAuthClient`), PKCE S256, `state`. `pending` is JSON-serialisable and belongs in the session.
- `oauth.start` reads the software name from NodeInfo and adapts the scopes: Pixelfed only `read`, Akkoma, Pleroma and Friendica without `profile`. `oauth.NoOAuth` if the service cannot confirm the wanted scopes; for `upload`, `offer` and `consent` the profile code follows ([ADR 0020](adr/0020-profile-code-sign-in.md)).
- `profile_code.start(home) -> pending`, `usable(pending)`, `check(pending) -> identity`: code in the description or a field of the actor document. `pending` belongs in the session; 30 minutes, 20 checks. Page: `GET|POST /login/code/`.
- `oauth.finish(pending, code, state) -> Grant(token, scopes, identity)`: exchange the code, check identity via `verify_credentials` against `pending`. `identity = {"acct", "url", "base", "name"}`, with a profile picture also `"avatar"` (address at the home service). `GET /konto/avatar/` passes through only one's own picture, `GET /avatar/?ref=` a commenter's picture; `ref` is the signed address, so the request cannot choose it (both in `apps/talks/avatar.py`, without storing).
- `oauth.revoke(base, token)`: best effort; not at Friendica, which would delete the tokens of everybody for our app.
- Scope names: `profile` (fallback `read:accounts`), `read:search`, `write:favourites`, `write:statuses`, `write:media`.
- `tokens.store(token, scopes, base) -> key`, `tokens.load(key) -> (token, scopes) | None`: files with mode 0600 in `ACTION_TOKEN_DIR`. Expiry `ACTION_TOKEN_SECONDS` (same as the session, 400 days) from last use; `load` extends it.
- `tokens.revoke(key, keep=None)`: delete locally and revoke at the home server. `tokens.delete(key)`: local only, for rejected tokens (HTTP 401).
- `api.resolve(base, token, uri) -> str` (local ID), `api.favourite(base, token, id, on: bool)`, `api.boost(base, token, id, on: bool)`,
  `api.post(base, token, text, *, reply_to=None, media_ids=(), language=None, idempotency_key=None) -> Post`,
  `api.upload_image(base, token, path, description) -> media_id`. Visibility always `public`.
- `conversation.load(base, status_id) -> Conversation(root: Post, replies: list[Post])`: anonymous, only `visibility == "public"`,
  each URI once, `replies` in tree order with `depth` (direct reply = 1) and `parent_uri`/`parent_acct`.
  Likes and boosts of the replies are queried **from the server of the respective post** (check URI, 60 s cache,
  limited and in parallel); not determinable = `None`.
- `Post`: dataclass with `id, uri, url, acct, name, author_url, text` (plain text, no HTML), `spoiler, created_at (datetime),
  favourites, boosts (int | None), depth, parent_uri, parent_acct, image_alt, avatar` (picture address from `avatar_static`, empty if none).

## Test peer (`tests/fakemasto.py`)

`FakeFediverse()` starts several Mastodon-like servers on `127.0.0.1` (one port each) with WebFinger, OAuth (PKCE; `/oauth/authorize`
redirects back for the stored account without asking), status, search, media and context API. Only with `FEDI_ALLOW_LOOPBACK`
are `http://127.0.0.1:port` targets allowed; handles for them are `name@127.0.0.1:port`.
