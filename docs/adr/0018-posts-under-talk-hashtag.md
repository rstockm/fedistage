# ADR-0018: Posts under a talk hashtag

- Status: Proposed
- Date: 2026-12-29
- Responsible: product and community
- Supersedes: none (extends [ADR-0010](0010-gespraech.md))
- Superseded by: none

## Context

ADR-0010 shows one conversation, the replies to the announcement; posts that only use a hashtag stay invisible.

## Decision

Posts under the hashtag of a talk are a second, clearly separated list below the thread. They are read anonymously from a few servers, not stored, and can be hidden afterwards by the speaker and by administrators (`is_staff`, [ADR 0015](0015-administration-and-deletion.md)). The reply tree stays the conversation of the talk. Hashtag suggestions come from plain rules.

## Alternatives

- Replies only, as before: posts under a hashtag stay invisible.
- A language model for suggestions: a further service, key and cost for a field the speaker checks anyway.
- Approve every hashtag post first: safer, but constant work for speakers.
- Store the posts or subscribe to them: needs moderation and deletion handling of an own copy.

## Consequences

Strangers can appear below a talk until hidden. The list is incomplete: each server knows only what reaches it.

## Verification

Tests with `tests/fakemasto.py`; before acceptance a check with real servers.

## Supersession

If unwanted posts become a burden, switch to approval. If suggestions from rules are mostly rejected, reassess them.
