# Tasks

A [demonstration](../../../docs/ux/fediverse.md) decides on the MVP. Per task, one traceable piece of evidence from the associated scenarios is enough. Only synthetic content; external actions only after approval of target and test accounts.

## 1. The conversation first

- [ ] 1.1 Walk through the story with two people as text. Record where they switch servers, type again or have to search for their place.
- [x] 1.2 Check on a test post with image reply on two independent home servers: Do question, reply, follow-up and reactions appear in the origin server's public thread? Compare parent relations with the originals. In case of gaps, clarify the concrete finding first. [Test log and script](../../../docs/proben/gespraech.md) – Done: [Result](../../../docs/proben/gespraech.md).

## 2. Build the flow

- [ ] 2.1 Document local start with `make setup`, `make demo`, `make dev` and `make check`. A second person can start and check the example without private access. – Start and commands are documented and checked locally; the trial by a second person is still pending.
- [ ] 2.2 Implement one account field and return to the task. Check upload and reaction with an active home session; a reaction creates no management account. – Implemented and checked with simulated servers; sign-in in the browser with real services is still pending.
- [x] 2.3 Store the file locally, process it in isolation and check it privately. PDF first, PPTX and ODP via the same PDF path. After publishing, show two talks in the profile. – Done (tests, `make smoke`).
- [x] 2.4 Implement dark player, search and fixed links with image card. After a correction, search leads to v2/18, the citation still to v1/17. Withdrawal blocks both versions. – Done (tests, `make smoke`).
- [x] 2.5 Connect a talk post and a deliberately shared image reply. Sam asks in the home service, Lea replies in the player. Compare indentation, originals, likes and boosts after reloading. – Done (`make smoke`, real run).
- [x] 2.6 Build a private suggestion form for a link. Offer PeerTube from 12:43 on the slide and a Pixelfed post on the talk, accept and remove them again. – Done (tests, `make smoke`).

The [acceptance](../../../specs/fedistage-mvp/SPEC.md) connects these tasks. [Approval for operation](../../../docs/betrieb.md) and later extensions are separate work steps outside this change.
