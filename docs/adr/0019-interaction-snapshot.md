# ADR-0019: Keep an hourly snapshot of interactions

- Status: Proposed
- Date: 2026-12-29
- Responsible: product and data protection
- Affected guideline: DATA-GUIDELINES.md §§1–3
- Supersedes: in part [ADR-0007](0007-statistik.md) (no own statistics, slide pictures count nowhere)
- Superseded by: none

## Context

The selection window of the overview ranks people, events and tags by interactions. That needs the numbers of all talks at once; asking their servers when the page opens would be slow and tie up web threads.

## Decision

The import worker writes one sum per talk and one picture address per speaker to `interactions.json` in the state directory, refreshed about hourly. The sum includes the reactions to the speaker's slide pictures and the likes and downloads of an imported origin. No visitor data, no history, no single reactions. The numbers on cards and talk pages stay as in ADR-0007.

## Alternatives

Fetching on request (slow, many outgoing requests per visitor); a database table (needs a migration, gains nothing for one writer).

## Consequences

Numbers lag up to an hour and keep the last value while a server is down. Entries of withdrawn talks disappear with the next write. The window's sum can differ from the numbers on a card.

## Verification

`tests/test_facets.py`; deleting the file only resets the numbers until the next round.

## Supersession

Decide anew if several workers run or if more than the sum is needed.
