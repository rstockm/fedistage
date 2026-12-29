## Context

See the proposal. The reasoning lives in [ADR-0010](../../../docs/adr/0010-gespraech.md).

## Decisions

- Slide pages and their permalinks are unchanged; only the conversation no longer depends on the slide.
- `SlidePost` rows of kind `question` stay in the database and are not read. Removing the choice would need a migration for no visible gain.
- Unsent reply drafts are kept per talk, so paging through slides does not lose them.

## Risks

This change modifies a requirement of `add-fedistage-mvp`, which is not archived yet. Archive the MVP first, or its older per-slide text returns to the specs.

Earlier comments keep the slide link in their text. That is their published content and stays.
