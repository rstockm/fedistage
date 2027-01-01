## Why

Sharing a slide means scrolling below it, which is impossible in full screen, and a link cannot be
handed to someone who only sees the screen.

## What Changes

- A share button beside full screen opens a panel at the stage, without scrolling.
- The panel and the card "Share this slide" show a QR code of the permanent link, which can be
  shown large or saved as PNG.
- New dependency: `segno` (pure Python, BSD-3-Clause, no further packages).

Non-goals: QR codes for the personal co-speaker links, short links, share buttons of other services.

## Capabilities

### New Capabilities

- `slide-sharing`: handing on the permanent link of a slide.
