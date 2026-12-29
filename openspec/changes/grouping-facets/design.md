# Design

Affected ADRs: [ADR-0019](../../../docs/adr/0019-interaction-snapshot.md) (amends ADR-0007).

## Data flow

- `run_imports` calls `interactions.refresh_one()` when idle: one announcement or one account that is older than an hour, at most one every 5 seconds. Result: `interactions.json` (written atomically, one writer).
- Per talk: likes + boosts + comments of the announcement, likes + boosts of the speaker's slide pictures (from that thread), plus likes + downloads of the imported origin. Views are reach, not interaction, and stay out.
- Picture: `GET /api/v1/accounts/lookup` at the home server of an announced talk, else at the domain of the address; delivered through the existing signed `/avatar/` address.
- The page builds the capsules from the groups it shows anyway, so search and filters apply. They are rendered hidden into the fragment; no further request. When idle the script preloads the first pictures.

## Failure behavior

Unreachable server: the last value stays, next try after an hour. No value: 0, initials. No worker: numbers of the origin only. No script: no tab, the grouped list as before. No permissions needed; only public data.

## Verification

`tests/test_facets.py` (numbers, order, cover, collection, failures), smoke test (open, jump, keep open across groupings, 320 and 768 px).
