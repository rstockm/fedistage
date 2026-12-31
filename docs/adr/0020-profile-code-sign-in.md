# ADR-0020: Profile code as a second way to sign in

- Status: Accepted (2026-12-31, Ralf Stockmann)
- Date: 2026-12-31
- Responsible: identity and security
- Affected guideline: GUIDELINES.md §§3.2, 8, 11
- Supersedes: in part [ADR-0003](0003-fediverse-anmeldung.md) (only one way to sign in)
- Superseded by: none

## Context

People with accounts at all relevant Fediverse services should be able to upload slides. PeerTube and Lemmy allow third-party sign-in only with a password, Misskey and Loops have their own interfaces. ADR-0003 postponed other proofs until there is a need.

## Decision

OAuth stays the first choice. Where it is not possible, the person puts a short-lived code into their public profile and FediStage reads it at the home service. The code is bound to browser session and account, works once and grants no permissions.

## Alternatives

- Passwords: ruled out.
- An adapter per service: more convenient, but permanent effort for each one and no solution for PeerTube and Lemmy.
- Code by direct message: needs an own actor with keys and inbox; PeerTube does not accept such messages.
- Status quo: excludes these people.

## Consequences

One way covers many services, including unknown ones. It takes more steps than OAuth and allows uploading and managing, but no reactions from FediStage. Services that do not show profiles publicly stay excluded.

## Verification

Automated tests for foreign, expired and used codes; sign-in with real accounts at PeerTube and Pixelfed. Change: [login-all-services](../../openspec/changes/login-all-services/proposal.md).

## Supersession

Decide anew if an important service hides profiles or many people give up at the code.
