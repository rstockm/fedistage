# ADR-0017: Shared events

- Status: Proposed
- Date: 2026-12-29
- Responsible: product and community
- Supersedes: none (extends the administrator role of [ADR-0015](0015-administration-and-deletion.md))
- Superseded by: none

## Context

The event of a talk was free text: one conference in several spellings, without dates, place or hashtag.

## Decision

Events are shared records of the instance, edited by those who spoke there and by administrators (`is_staff`, [ADR 0015](0015-administration-and-deletion.md)). Wikidata is asked on request as a source of values; the instance keeps its own copy.

## Alternatives

- Free text as before: no dates, no hashtag, several spellings.
- Only admins maintain events: safer, but constant work for the operator.
- A language model for the lookup: a further service, key and cost; it can invent dates and hashtags.

## Consequences

Events can be changed by everyone who spoke there, without history beyond the last change. An event stays when its last talk is deleted; without published talks only administrators see its page.

## Verification

Tests in `tests/test_events.py` and `tests/test_wikidata.py`; before acceptance a check with a real event.

## Supersession

If events are changed wrongly and often, restrict editing to admins or add a history.
