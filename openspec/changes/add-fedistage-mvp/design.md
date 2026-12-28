# Design

## Context

The MVP is meant to prove the [story around slide 17](../../../docs/ux/fediverse.md) with a real conversation. So far there is a local click model and no existing data. The technical decisions are proposals.

## Goals / Non-Goals

A self-hostable web app, one existing Fediverse account per person and one public conversation thread per talk. For the first trial we use the existing Mastodon API. Own inbox, outbox, signing keys, delivery jobs and a separate federation process are dropped.

## Decisions

### Show an existing conversation

1. Lea publishes the slides locally. Only on **Announce in the Fediverse** and after explicit consent does Lea's home service send the public main post with the permanent talk address. FediStage stores its server, local status ID, global URI and web address with the talk.
2. **Post as image** sends, for a slide chosen by Lea, the rendered image with alt text and permalink as a direct reply. The assignment to the specific version and slide is kept. When opened again, FediStage shows the existing post.
3. The player loads the public main post and its `context` from the origin server. There, `in_reply_to_id` determines the parents, and `uri` identifies the original across server boundaries. The image post assigns the entire branch to the slide. A first question in the player without an image post replies to the main post with a fixed slide link. For this, the app remembers the confirmed post URI and the slide. Unconnected link posts are left out.
4. Show only `public` with a proven relation. Render external text safely, respect content warnings and link to the original. Reload on opening and after actions. Take likes and boosts from the main post, query those of comments from the respective comment server, count visible human replies in the tree. No local copies of comment texts and no own reaction lists.
5. For direct actions, resolve the target URI at the acting person's home service, check author and URI and use its local ID. Replies are addressed to the direct predecessor. If confirmation is missing, do not feign success. The slides work independently of fetching the conversation.

[Conversation and limits](../../../docs/adr/0010-gespraech.md) · [Action permissions](../../../docs/adr/0006-beteiligung.md) · [Counting](../../../docs/adr/0007-statistik.md)

### One installation

- [Django with templates and SQLite](../../../docs/adr/0002-service-app.md). One web service and one [serial, isolated import](../../../docs/adr/0004-dokumentimport.md). Original, PDF, slide images and cards are stored protected in [`STATE_DIR/files/`](../../../docs/adr/0009-lokale-dateien.md). No direct file access through the proxy.
- One account owns several talks, each talk several fixed versions, each version an ordered list of slides. Publishing switches the complete version, the profile and the FTS5 index together. A withdrawal blocks all local output including cards. The person manages external posts at their service.
- [Fixed URLs](../../../docs/adr/0005-folienadressen.md): `/p/{id}/` for the current talk, `/p/{id}/v/{n}/` for a version, `/p/{id}/v/{n}/s/{k}/` for the slide. Every HTML response contains text, navigation and Open Graph including an absolute image address. The PNG shows the whole slide fitted into 1,200 × 630 pixels.
- A material suggestion stores sender, talk, optionally slide, HTTPS link and decision. The target stays private until accepted. The speaker checks the original themselves. Keep PeerTube timestamps in the link. No preview fetches, media copies or external players.
- Consistently dark, responsive interface in German and English with original slide colors, semantic HTML, visible focus and reachable actions from 320 CSS pixels.

### Permissions

[OAuth with PKCE](../../../docs/adr/0003-fediverse-anmeldung.md) for the first compatible service. One account field, bound return, verify identity. Write permissions only for the chosen action, short-lived on the server, disconnectable. Only talk management needs a local account. No automatic post on login, upload or opening a URL.

HTTPS, secure session, CSRF and object checks for changes. Only verified public network targets for server fetches, limited responses and run times. No tokens, private texts or search queries in logs. No execution of external documents without isolation.

## Risks / Trade-offs

The home server may miss public replies or reactions. Therefore check a real branch across two servers before further implementation. The [practical check](../../../docs/fediverse-praxis.md) documents API limits. A plain link card depends on the client. Without support for direct actions, the way to the original remains.

## Migration Plan

Empty installation with synthetic examples and controlled counterparts. [Shared source](../../../docs/adr/0001-verteilung.md) and [operating paths](../../../docs/adr/0008-betriebswege.md) are kept. Public installation, release and data takeover belong to the later pilot.

## Open Questions

Does the home server deliver the complete example conversation including a nested reply and its reactions? How many consents do Lea and Sam actually need?
