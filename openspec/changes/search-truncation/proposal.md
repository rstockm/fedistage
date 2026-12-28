## Why

Sam remembers a talk about northern lights and types “licht”. Search only finds words that begin with it, so “Polarlicht” stays hidden. German compounds make this common.

## What Changes

- Search finds every word also as part of a longer word: beginning, middle and end. No wildcard or option needed.

Non-goals: typo tolerance, word stems, a different database or search service, changes to the interface.

## Capabilities

### New Capabilities

- `slide-search`: matching of search words against slide texts.

### Modified Capabilities

None.

## Impact

`apps/talks/search.py` and its tests. No migration, no reindexing, no new dependency.
