# Grouped search results

## Why

The overview groups talks, but a search drops the grouping and only lists single slides.

## What Changes

- A search shows its hits as talks (default) or as slides.
- The grouping switch applies to both.

## Capabilities

### New Capabilities

- `talk-search-views`: the two views of search results and their grouping.

### Modified Capabilities

None.

## Impact

Overview view, templates, script and style. No migration, no new dependency. Grouped slide hits are ordered by their talks, by relevance only within one talk.
