# ADR-0006: Act directly in the player with the home account

- Status: Proposed
- Date: 2026-12-20
- Responsible: community and security
- Affected guideline: GUIDELINES.md §§2, 6.3, 11; OPERATIONS-GUIDELINES.md §§1, 3
- Supersedes: none
- Superseded by: none

## Context

Sam wants to set a heart or ask a question. A registration and repeated switching to the home service interrupt the talk.

## Decision

The chosen action directly starts the matching authorisation with [account check](0003-fediverse-anmeldung.md). Like, boost and reply are requested in one joint consent (`read:search`, `write:favourites`, `write:statuses`), the image permission only with the slide image. Plain sign-in stays with the profile permission. The account, the final content and the target are visible before sending.

| Action on Mastodon | Additionally required permission |
|---|---|
| Resolve a foreign target post on one's own server | `read:search` |
| Favourite and undo | `write:favourites` |
| Announce, boost, undo boost, reply | `write:statuses` (also allows editing and deleting one's own posts) |
| Upload a slide image as the speaker | `write:media` in addition to posting |

The [status API](https://docs.joinmastodon.org/methods/statuses/) expects a local target ID of the acting home server. After [resolving the URI](https://docs.joinmastodon.org/methods/search/#v2), check author and target. Determine the direct predecessor and the public visibility before sending. State changes only by deliberate, CSRF-protected POST. A login sends nothing.

Return to the slide and the draft in the same tab. On account switch, do not carry over another account's input. Sign-in and action permissions last until explicit logout, even long after the browser was closed. Technical limit: browsers keep cookies for at most 400 days; every day of use restarts the period for session and token. Keep tokens protected server-side and volatile only: after a restart or deployment a new consent may be needed. No tokens in browser data, backups or logs. Disconnecting and logging out end local access; revoke logged-out, replaced and expired tokens where possible (expired ones the next time a token is stored). If the home server rejects a token, it is discarded and consent is requested again.

Price of this decision: write tokens stay on the server for a long time, a break-in can do more damage, and the first consent covers more than the chosen action. Rejected: one hour from creation (constant prompting) and 7 days from last use ([Issue #9](https://github.com/rstockm/fedistage/issues/9)).

## Alternatives

Without write permission, offer the link to the original. An opened window is no proof of a performed action.

## Consequences

A new permission may require consent. With active approval one click is enough. There is no local substitute reaction.

## Verification

Check like and undo on the talk, a real reply to Sam, and cancellation without sending or account creation.

## Supersession

Adopt narrower permissions or a shorter way as soon as it demonstrably works on the target server.
