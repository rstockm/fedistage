## Context

`oauth.py` knows one way: Mastodon-like OAuth. Uploading needs only `profile`, and the token is discarded at once. Findings of 2026-12-31 from source code, documentation and anonymous requests; **no sign-in with a real account was tested**:

| Service | Finding |
|---|---|
| Pixelfed | Registers any scope, but knows only `read`, `write`, `follow`, `push`. No `uri` in the identity, no `/oauth/revoke`. |
| Akkoma, older Pleroma | Accept `profile` at registration, then refuse the identity. `read:accounts` works. |
| Friendica | Drops `profile` silently; `read:accounts` works. `/oauth/revoke` seems to delete the tokens of all people for our app. |
| Sharkey | Asks for all registered permissions even for a plain sign-in. |
| PeerTube, Lemmy | Third-party sign-in only with a password. |
| Misskey, Loops | Own interfaces. |

Our WebFinger lookup data and an unsigned profile request worked on sampled servers of PeerTube, Lemmy, Misskey, Loops, NodeBB, WordPress and Ghost. mastodon.social refuses unsigned requests and pixelfed.social returns a profile without description; both use OAuth.

## Decisions

- **Choose by NodeInfo.** A small table by software name; if NodeInfo is missing, behave as today.
  - Pixelfed: register and request `read` only.
  - Akkoma, Pleroma, Friendica: the existing scope list without `profile`.
  - Misskey, Loops: profile code. Sharkey: profile code for `upload` and `offer`, OAuth as today for reactions.
  - Everyone else: OAuth as today. If registration is answered with 4xx or without valid credentials: profile code. Network errors, 429 and 5xx stay errors.
- **Existing registrations.** `_register` registers again if the stored scopes do not match the table. No migration.
- **`read` proves identity** in `covers`, but is never stored as an action token.
- **No revoke at Friendica.** The token is only discarded locally. The same holds in effect for Pixelfed, which has no revoke.
- **Profile code** in `apps/fedi/profile_code.py`: `start(home)` and `check(pending)`. The state lives in the session: account, actor URL, code with at least 80 random bits, creation time, number of checks (at most 20).
  - Read the actor through the hardened `http` layer with `Accept: application/activity+json`, and with a random query parameter against caches (misskey.io caches profiles for up to four hours); on an error once more without it.
  - `id` must equal the actor URL confirmed by `discover`. Reject `Group`. Search only `summary` and the values of `attachment`, as text without HTML.
  - Same `identity` format as OAuth, so sessions, ownership and header stay unchanged. `url` and `icon` are only taken over after `http.check_url`.
- **Shared completion.** The part of `callback` after the grant becomes one function for both ways.
- **Page.** Code with a copy button, three short steps, "Check". It says: use only a code you requested here yourself.

## Risks / Trade-offs

- Someone could talk a person into publishing a foreign code → warning on the page, short life, code names FediStage.
- The code is visible publicly for a moment → worthless outside the session that requested it.
- The code way is needed again for each new sign-in → sessions last 400 days.
- `read` at Pixelfed and Friendica covers more than the profile → used for one request, then discarded; the consent page of the service shows it.
- Services with restricted profiles stay locked out → clear message. Signed requests only if this proves to be a real gap.

## Rollout

No data change. Going back means deploying the previous version; accounts and talks remain, people without OAuth can then no longer sign in anew.
