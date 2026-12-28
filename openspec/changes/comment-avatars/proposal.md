## Why

Comments show only an initial. With profile pictures, readers see at a glance who is talking.

## What Changes

- Each comment shows the author's profile picture; the initial stays as fallback.

Non-goals: storing pictures, pictures on phones (styleguide: no avatar there), animated pictures.

## Capabilities

### New Capabilities

- `comment-avatars`: profile pictures in the conversation.

### Modified Capabilities

None.

## Impact

`apps/fedi/conversation.py`, `apps/talks/avatar.py`, conversation template, `static/app.css`, `static/app.js`.
