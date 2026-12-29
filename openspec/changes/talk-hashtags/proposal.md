## Why

Conversations about a talk also happen outside the reply tree of its announcement, under a hashtag. Builds on the change `event-directory`.

## What Changes

- A talk can have a hashtag. Up to three suggestions come from its title by plain rules.
- The announcement is prefilled with the hashtags of talk and event.
- Below the conversation, public posts under the talk hashtag are shown. Speaker and administrators (`is_staff`) can hide posts and accounts.

Non-goals: a language model, replying from the player to hashtag posts, counting them on cards, collecting posts under the event hashtag.

## Capabilities

### New Capabilities

- `talk-hashtags`: hashtags of talks, and the posts under them.

### Modified Capabilities

None (the conversation below the announcement stays as specified).

## Impact

Migration `0006_hashtags`. New settings `HASHTAG_SERVERS` and `HASHTAG_CACHE_SECONDS`. New outgoing requests to hashtag timelines. No new dependency.
