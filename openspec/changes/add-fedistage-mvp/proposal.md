# Proposal

## Why

Sam asks a question about slide 17 in their own app. Lea replies in the player and links to 12:43 in PeerTube. Jo offers a photo from Pixelfed. In this way, [a single story](../../../docs/ux/fediverse.md) shows how free services can work together with existing accounts.

## What Changes

- One entry with an existing account, local files, private preview and fixed slide links with an image card.
- The speaker's public talk post connects both views of the conversation. Likes and boosts apply to the presentation. A deliberately shared image post connects replies with the slide.
- A private suggestion contains a link. The speaker decides whether to add it.

### Non-Goals

Own ActivityPub server, parallel local discussion, further sign-in methods, Nextcloud, media hosting, detailed statistics and operations automation. The public pilot needs separate approval.

## Capabilities

### New Capabilities

- `fediverse-login`: confirm an existing account and return to the task.
- `document-import`: process PDF, PPTX and ODP locally and privately.
- `publication`: manage talks, publishing, versions and withdrawal.
- `slide-player`: find, read and cite with image preview.
- `federated-conversation`: react to the talk with the home account and reply from both sides.
- `material-offers`: privately suggest a link, accept or remove it.
- `service-operations`: start and check the demonstration independently from the same source state.

### Modified Capabilities

None. The project is in planning.

## Impact

For the first trial we use the [existing interface of the home service](../../../docs/fediverse-praxis.md). Its public thread may be limited. The test across two servers therefore comes first. [Design](design.md) · [Scope and later steps](../../../docs/projektplan.md)
