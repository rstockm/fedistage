# ADR-0003: One entry point via the existing Fediverse account

- Status: Proposed
- Date: 2026-12-20
- Responsible: identity and security
- Affected guideline: GUIDELINES.md §§3.2, 8, 11; OPERATIONS-GUIDELINES.md §§1, 3
- Supersedes: none
- Superseded by: in part [ADR-0020](0020-profile-code-sign-in.md) (second way by profile code)

## Context

The person knows their profile. FediStage needs proof that they are entitled to control it. An existing session with the home service can shorten the way.

## Decision

Support one way well in the MVP: [OAuth Authorization Code with PKCE S256](https://docs.joinmastodon.org/spec/oauth/), first on Mastodon. One field accepts a handle or profile link. Check the personal profile and the responsible origin via [WebFinger](https://www.rfc-editor.org/rfc/rfc7033). Allow only public HTTPS targets with checked name resolution. No redirects to unconfirmed targets.

Bind the expected profile, issuer, session, one-time `state`, exact callback address and internal return target to the process. With the minimal profile permission, match the [confirmed identity](https://docs.joinmastodon.org/methods/accounts/#verify_credentials). Then discard pure login tokens and revoke them where possible. No password at FediStage. No silent switch to another account.

Only for talk management is a permanent local account created, bound to the verified identity. For suggestions, proof of the account is enough. The direct way to a [reaction](0006-beteiligung.md) connects identity and the required permission in one authorisation.

## Alternatives

[FediDB](../fediverse-praxis.md) shows ways via direct message and profile marker. These increase effort and possible errors and grant no permissions for direct reactions. Examine only once there is a proven need.

## Consequences

The MVP supports services with compatible login. Other services remain test targets. A missing possibility is explained directly. Reading and sharing stay open.

## Verification

Paste a profile, confirm once with the home service and return to the task you started. With a wrong account or on cancellation, no access is created.

## Supersession

Decide anew if an important target group cannot use the existing way.
