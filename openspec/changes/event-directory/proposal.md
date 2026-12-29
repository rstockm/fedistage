## Why

`Talk.event` was free text: the same conference appeared in several spellings, and nothing could be said about it.

## What Changes

- Events become shared records (name, dates, place, website, hashtag, Wikidata ID) with a page of their talks. Everyone with a published talk at an event may edit it; administrators (`is_staff`, change `talk-deletion`) may edit all.
- On request, the edit page searches Wikidata and takes over its values.
- The event hashtag is shown on the event page, the event groups of the overview and the talk page.

Non-goals: hashtags of talks and posts under them (change `talk-hashtags`), deleting events, GND or other directories.

## Capabilities

### New Capabilities

- `event-directory`: shared events, who may change them, lookup in Wikidata.

### Modified Capabilities

None.

## Impact

Migration `0005_events` (creates events from the existing names). No new setting. New outgoing requests to wikidata.org, on request only. No new dependency.
