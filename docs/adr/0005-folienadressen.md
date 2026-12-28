# ADR-0005: One talk, fixed versions, one web page per slide

- Status: Proposed
- Date: 2026-12-20
- Responsible: publication and player
- Affected guideline: GUIDELINES.md §§4–6, 8; DATA-GUIDELINES.md §§2, 5
- Supersedes: none
- Superseded by: none

## Context

The speaker corrects a mistake. The conference wants to always show the current version, a reader wants to quote the slide as it was shown back then. Search engines and Fediverse clients often fetch only the HTML.

## Decision

The main address `/p/{id}/` shows the current published version. `/p/{id}/v/{n}/` and `/p/{id}/v/{n}/s/{k}/` address a specific publication and its slide, counting from 1. IDs are random UUIDs; assigned numbers are never reused. Title, file name and brand are not part of the key.

On release, order, files, text including manual corrections and bibliographic data are frozen. A correction creates a new version. A recording added later, material links and the discussion belong to the talk. Slide comments additionally keep their exact location.

Every slide delivers, server-side, a responsive image, text, navigation and its own metadata. A link card shows the specific slide. Archive versions stay reachable until withdrawal, search uses the current state. Withdrawn addresses respond with `410` without payload content.

[Examination of cards and Mastodon](../fediverse-praxis.md): the server-side pattern with its own PNG (1,200 × 630), `canonical`, `og:url`, `og:image` and image description can be integrated directly into the slide page. Revalidate before reuse. A speaker who deliberately [posts a slide as an image](0010-gespraech.md) attaches the image with alt text and fixed web address to the post.

## Alternatives

A PDF with `#page=17` offers no separate HTTP request for the preview. A browser PDF player as the only way makes mobile view, search and semantic text harder. Addressing by slide number only shifts quotes with every insertion.

## Consequences

Previews and versions increase the data volume. Withdrawal also affects image, link card and search index. Images posted via one's own home service and copies made by others may still be reachable.

## Verification

The [congress test](../projektplan.md) checks the move from slide 17 to 18, direct access without JavaScript, preview text, HTTP status after withdrawal and links on two separate domains.

## Supersession

A change to the public URL contract needs proof of compatibility and migration for existing quotes beforehand.
