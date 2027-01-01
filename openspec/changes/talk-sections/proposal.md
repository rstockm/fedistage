# The sections of a talk on the phone

## Why

On a phone the page of a talk is easily eight screens long, half of it the conversation. Nothing at the top says that there is a conversation, and the way there and back to the slide is a long swipe.

## What Changes

- On phones a bar stays at the top once the slide has left the window: text, about, material, links, conversation. One tap jumps, the current section is marked.
- The slide itself moves into the bar while one scrolls down and becomes the way back; scrolling up again, it grows back into its place.

Non-goals: desktop and tablets, phones held sideways, navigation within a long conversation.

## Capabilities

### New Capabilities

- `talk-sections`: moving between slide and sections of a talk on a phone.

### Modified Capabilities

None.

## Impact

`player.html`, the player in `static/app.js`, `static/app.css`, translations, `tests/smoke.py`, style guide and README. No server logic, no migration, no new dependency.
