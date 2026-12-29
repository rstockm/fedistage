# FediStage · One talk, many services, one conversation

> “This service is meant to show for the first time how the Fediverse could work together if everyone made an effort.”

**MVP draft · 20 December 2026.** A self-hostable alternative to SlideShare is our example of this. We want to see how far we get with a real talk, existing accounts and the interfaces of the services involved.

## If this works, we have an MVP

1. **Lea publishes.** She enters her Fediverse account once, confirms it with her own service and uploads her slides. She checks the private preview and releases the talk.
2. **Sam sees slide 17.** Lea announces the talk from her account and shares the selected slide as an image below it. Sam sees the image in their own app. The link opens the slide without signing in.
3. **The two talk to each other.** Sam asks a question below the image. Lea replies in the player. Sam replies back from their own app. Both see who replied to whom. A like or boost in the player always applies to the talk. Nobody needs a new account to react.
4. **The audience adds to the talk.** Robin offers the PeerTube link from 12:43, Jo a Pixelfed post. Lea decides for each link. The media stay with their services.
5. **The citation stays correct.** Lea inserts a slide. Search now finds “Polarlicht” on v2/18. The old link, the image and the conversation stay on v1/17.

[The story in detail](ux/fediverse.md) · [First upload](ux/erstes-hochladen.md) · [Acceptance](../specs/fedistage-mvp/SPEC.md) · [Task list](../openspec/changes/add-fedistage-mvp/tasks.md)

## How we start small

**Check step 3 first.** One test post, one slide image and two independent home servers are enough. An existing Mastodon server can provide the public conversation tree. We compare the thread in the player with the originals. Only if an essential post is missing do we investigate what the existing path lacks. [Findings and limits](fediverse-praxis.md) · [Proposal on the conversation](adr/0010-gespraech.md)

**Then attach the slides.** One common path for PDF, PPTX and ODP, starting with PDF. A dark, responsive interface in German and English, several talks per profile, full-text search, permanent links and a separate image preview for each slide. Files stay with the app. A link is enough to offer material.

**One sign-in path first.** We try out OAuth with an existing session on a compatible service, Mastodon first. Friendica, Pixelfed and PeerTube remain further test targets. For photos and recordings, the public post link is already enough. We introduce a new sign-in method only when a gap has been observed.

## What can wait

| When | Scope |
|---|---|
| Before the public pilot | Check license obligations, privacy, moderation, deletion, a secure import environment, backup and restore, and installation and update on Linux and Cloudron. Own instance via Cloudron CLI at `https://fedistage.wolkenbar.de`, only on request. |
| When actually needed | Further sign-in methods, own ActivityPub delivery, detailed statistics, ZIP export, automatic media checks, multiple offers, storage quotas and special gestures. |

The MVP is a controlled demonstration. Private drafts, secure sign-in, isolated import, deliberate release and protection of private messages apply from the start. For 40C3 we use invented content. External trials need approved test accounts and targets. A simulation is labelled as such.

## Decisions

[ADR-0001](adr/0001-verteilung.md) is accepted: one shared GitHub source for independent installations and updates. [ADR-0014](adr/0014-speicher-backends.md) (store for files) is accepted too. The other technical ADRs are proposals. The [technical design](../openspec/changes/add-fedistage-mvp/design.md) describes the MVP. The [operations documents](betrieb.md) and the [further views](ux/README.md) serve later expansion. The [click model](ux/index.html) remains an earlier draft. Further visuals wait until after the text trial.
