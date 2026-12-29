## Why

Replies in the Fediverse belong to a post, not to a slide. Binding questions to single slides split one thread into partial views that no other app shows.

## What Changes

- The player shows the whole thread of the announcement on every slide; the switch "this slide / whole talk" is removed.
- A new comment from the player replies to the announcement. No slide link is appended.
- Slide pictures posted by the speaker stay, marked in the thread with a link to their slide.

## Capabilities

### Modified Capabilities

- `federated-conversation`: conversation per talk instead of per slide.

## Impact

Conversation views and templates, translations, ADR-0010. No model change or migration: stored question assignments are ignored. Old links with `?alle=1` keep working.
