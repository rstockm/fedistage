# ADR-0007: Show reactions on the talk

- Status: Proposed
- Date: 2026-12-20
- Responsible: product and data protection
- Affected guideline: GUIDELINES.md §§4.1, 5; DATA-GUIDELINES.md §§1–3, 9
- Supersedes: none
- Superseded by: none

## Context

Sam wants to know how the whole talk is received. Paging through or a new version does not change the talk.

## Decision

For the [connected main post](0010-gespraech.md) we take `favourites_count` and `reblogs_count` from the origin server. We count comments from the visible human replies in the whole delivered tree, each URI once. The main post and the linked slide images do not count as comments.

FediStage queries likes and boosts on individual comments from the server of the respective comment, because the origin server does not know them completely ([probe](../proben/gespraech.md)). The response is cached for 60 seconds; if it cannot be determined, the number stays hidden. The queries are anonymous, time-limited and go only to public network targets. Reactions to images flow into no number. No per-slide counters, visitor profiles or own statistics database.

## Alternatives

Counting individual events ourselves requires a second data store and handling of undos. View counts can be assessed separately later.

## Consequences

The numbers describe the state of the delivering server. When a conversation is opened, FediStage contacts the commenters' servers. Missing values stay unknown. A copied link changes no number.

## Verification

Set a like, page through and switch the slide filter. The talk value stays the same. A like on a reply does not change it.

## Supersession

Decide anew only if there is a concrete need for further analysis.
