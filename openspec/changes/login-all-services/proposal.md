## Why

Anyone who wants to upload slides can only sign in with a service that behaves like Mastodon. Pixelfed, PeerTube, Lemmy, Misskey and others are locked out ([issue #3](https://github.com/rstockm/fedistage/issues/3)), although uploading only needs proof that the account is theirs.

## What Changes

- Sign-in at the home service (OAuth) also works with Pixelfed, Friendica, Akkoma and Pleroma: ask for the permission each one understands.
- New second way for all other services: put a short-lived code into the profile, let FediStage check it, remove it again. No password, no permissions.
- FediStage picks the way itself. The account field stays the only input and also accepts the profile links of these services.
- If sign-in at the home service fails or is cancelled, the profile code is offered.

Non-goals: announcing, replying, liking or boosting for newly supported services; own API adapters (Misskey, Loops, Mbin); an own ActivityPub actor, signed requests or codes by direct message; PeerTube channels and other group accounts.

## Capabilities

### New Capabilities

- `service-login`: sign-in for uploading with accounts of different Fediverse services.

### Modified Capabilities

None. The requirement "One field and return to the task" of `add-fedistage-mvp` stays valid.

## Impact

`apps/fedi/oauth.py`, new `apps/fedi/profile_code.py`, `apps/talks/access.py`, `apps/talks/views_auth.py`, `apps/talks/urls.py`, `templates/talks/`, `locale/`, `tests/fakemasto.py`, README and `docs/schnittstellen.md`. No migration, no new dependency. Decision: [ADR-0020](../../../docs/adr/0020-profile-code-sign-in.md).
