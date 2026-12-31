# ADR-0021: One owner, co-speakers by personal link

- Status: Accepted (2026-12-31, Ralf Stockmann)
- Date: 2026-12-31
- Responsible: product, identity and security
- Supersedes: none (extends [ADR-0003](0003-fediverse-anmeldung.md))
- Superseded by: none

## Context

Talks are often given by several people. One of them uploads. The others should be named and asked, even if they have no Fediverse account and do not want one.

## Decision

A talk keeps exactly one owner with all rights and the responsibility. Co-speakers are names with a consent. Each gets a personal link, passed on by the owner. Through it they agree, optionally with a proven account, or decline. The owner may confirm an agreement given in person, but not override a refusal. Nothing is published while an answer is missing. After publication, co-speakers can remove their own name, but not the talk.

## Alternatives

- Several owners with equal rights: needs rules for disagreement, and any lost account endangers the talk.
- Owner enters the accounts, FediStage asks by direct message: needs more permissions, reaches wrong people after typing errors and excludes persons without an account.
- Invitation by mail: a further service and stored addresses.
- Only a checkbox of the owner: simplest, but the others neither see the slides nor can they remove their name.
- Co-speakers may withdraw the talk: stronger protection, but everyone holding a link could take it offline.
- Status quo: only one person is named.

## Consequences

Persons without an account take part on equal terms, and no access data is shared. Only a linked account is proof; an answer without one is worth as much as the owner's word. Whoever holds the link sees the private preview. Anyone who wants the whole talk removed has to turn to the owner or the operator.

## Verification

Automated tests of the change [co-speakers](../../openspec/changes/co-speakers/proposal.md); one real talk with a linked co-speaker and one without an account.

## Supersession

Decide anew if co-speakers regularly need to edit or if owners often cannot be reached.
