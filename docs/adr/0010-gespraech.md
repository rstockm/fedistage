# ADR-0010: Use the talk post on the home server

- Status: Proposed
- Date: 2026-12-20
- Responsible: federation and product
- Affected guideline: GUIDELINES.md §§2, 6.3, 8, 11; OPERATIONS-GUIDELINES.md §§1, 3
- Supersedes: none
- Superseded by: none

## Context

A link card shows an image. For a discussion across service boundaries, Sam and Lea also need a post that both can reply to.

## Decision

For the first attempt we use the existing home server of the speaker. It handles ActivityPub, delivery and the public view of the conversation. The [Mastodon API](../fediverse-praxis.md) is the first test path.

| Item | Assignment |
|---|---|
| Talk | Lea deliberately announces it via their account. The post with the main address stays the same after a correction. It is the target for likes and boosts. |
| Slide | Every slide has its own [web page with image card](0005-folienadressen.md), but no conversation of its own: the Fediverse has no counterpart for it. When Lea posts a slide as an image, FediStage stores the URI of this image reply to mark it in the thread. |
| Comment | A new comment from the player replies to the announcement, from whichever slide it is written. Every slide page shows the whole thread ([change](../../openspec/changes/talk-conversation/proposal.md)). |
| Follow-up reply | It replies to the direct predecessor. The reply field pre-fills the `@` mentions (person replied to, speaker) visibly and editably. The display links to the respective original. |

When opening and after actions, read the public main post and `GET /api/v1/statuses/:id/context` on its server. Build the tree from `descendants` with `in_reply_to_id`. Local IDs apply only on this server. For [actions on other servers](0006-beteiligung.md), resolve the global `uri`. Show only public, assignable posts and their [reactions](0007-statistik.md).

## Alternatives

An own service actor with inbox, outbox and delivery process would be an option if the home server demonstrably does not fulfil the core task. A second local discussion would split the conversation.

## Consequences

Without Lea's announcement, web links and image cards remain available. The course of the conversation depends on their server and its retrieval limits. Replies may be missing with foreign instances. On withdrawal FediStage blocks the local content. The person keeps control over their already posted posts and images at the home service.

## Verification

With approval, compare the [four test posts](../ux/fediverse.md) on two independent servers. In the player, question, direct reply, follow-up question and second direct reply, including available reactions, must match the originals.

## Supersession

If this probe shows a wrong or incomplete course even after refreshing, investigate the missing step and reassess the model before acceptance.
