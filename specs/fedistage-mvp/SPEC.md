# FediStage · How we recognize the MVP

**Risk level: Epic · Planning.** One story on phone and desktop, with two independent home servers and invented content. Acceptance is pending.

| Step | Observable result |
|---|---|
| [Account](../../openspec/changes/add-fedistage-mvp/specs/fediverse-login/spec.md) | Lea enters their profile once and confirms it at the trusted service. With an active home session, one authorization is enough for the desired access. |
| [File](../../openspec/changes/add-fedistage-mvp/specs/document-import/spec.md) and [publishing](../../openspec/changes/add-fedistage-mvp/specs/publication/spec.md) | Lea checks the private preview. Only after publishing is the talk public. PDF, PPTX and ODP lead to the same player. |
| [Slide](../../openspec/changes/add-fedistage-mvp/specs/slide-player/spec.md) | “Polarlicht” finds v1/17. Sam sees the shared image and opens the correct slide anonymously. After the correction, search finds v2/18, the old citation stays at v1/17. |
| [Conversation](../../openspec/changes/add-fedistage-mvp/specs/federated-conversation/spec.md) | Sam asks in the home service, Lea replies in the player, Sam and Jo reply at different levels. All four public posts, direct parents, originals and available reactions are correct after reloading. With active approval, a like needs one click. Likes and boosts apply to the talk. |
| [Material](../../openspec/changes/add-fedistage-mvp/specs/material-offers/spec.md) | Robin offers PeerTube at 12:43, Jo a Pixelfed link. Only accepted references become public. Both sides can remove them. |

**Prove the conversation first.** A simulated reply is not enough for this. Per trial, server versions, device, observed steps and result suffice. A missing post in the example is an open finding. External services may limit the view of other conversations.

The [local start](../../openspec/changes/add-fedistage-mvp/specs/service-operations/spec.md) must be possible without production access. [Operational check and public approval](../../docs/betrieb.md) follow separately. [Project plan](../../docs/projektplan.md) · [Tasks](../../openspec/changes/add-fedistage-mvp/tasks.md)
