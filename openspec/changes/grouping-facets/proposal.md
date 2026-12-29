# Jump to a group from the overview

## Why

The grouped overview is long: 122 tags or 30 events are only found by scrolling. A visitor looking for the talks of one person or of "98. Deutscher Bibliothekartag" wants to see all choices at once, with what gets attention, and jump there.

## What Changes

- The chosen grouping gets a tab with an arrow; it unrolls a selection window and pushes the results down.
- One capsule per group: name, sum of interactions, number of talks, first slide of the latest talk; people with their picture.
- Years newest first, everything else by interactions.
- The import worker collects numbers and pictures hourly; the page reads only this snapshot.

Non-goals: filtering by the capsules, live numbers, views of the imported platform, search inside the window.

## Capabilities

### New Capabilities

- `grouping-facets`: the selection window of the overview.

### Modified Capabilities

None.

## Impact

Overview view and templates, script, style, import worker. New file `interactions.json` in the state directory; new anonymous request to the speaker's home server (account lookup). No migration, no new dependency.
