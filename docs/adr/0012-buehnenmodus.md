# ADR-0012: Present talks from FediStage and steer them remotely

- Status: Proposed
- Date: 2026-12-29
- Responsible: publication and player
- Affected guideline: GUIDELINES.md §§3.2, 4–6, 8; DATA-GUIDELINES.md §§2, 5
- Supersedes: none
- Superseded by: none

## Context

FediStage shows talks after the event. On stage, speakers still use something else. They should be able to present directly from FediStage and steer the projector from a phone ([#28](https://github.com/rstockm/fedistage/issues/28)), also with several people at once ([#29](https://github.com/rstockm/fedistage/issues/29)).

This ADR covers the slide formats we already import: PDF, PPTX and ODP. The public player is the subject of [ADR-0011 (draft)](https://github.com/rstockm/fedistage/pull/25). Running uploaded HTML and JavaScript changes the security model and needs its own ADR.

Constraints:

- The public slide pages stay as they are ([ADR-0005](0005-folienadressen.md)).
- There are only two web workers. One permanently open connection per device would block them.
- No Node, no message broker ([ADR-0002](0002-service-app.md)).

## Decision

Proposed: a **stage mode** with an optional **remote**.

**Stage page.** The owner opens it for a finished draft or a published version. It fills the screen, shows the existing slide images and reacts to keyboard, clicker and touch. It loads all slides at the start and also works without a remote.

**Remote.** "Connect remote" shows a link and a QR code. The remote shows the current and next slide, back/next, a jump list, black screen and a stopwatch. Several remotes can be connected at once; all have equal rights.

**Access without an account.** Whoever has the link can steer, and see the slides of this version, even if it is still a draft. Therefore:

- The link carries a random key of at least 128 bits after `#`, so it does not appear in server logs. The remote exchanges it by POST for an `HttpOnly` cookie limited to this stage session. The server stores only hashes.
- Access is limited to this one performance. It ends when the owner ends the session or withdraws the talk, and after 12 hours at the latest.
- The stage page shows how many remotes are connected. The owner can revoke access for all of them and issue a new link without interrupting the talk.
- The key permits nothing else: no editing, publishing or posting, no other versions.

**Private notes** are not part of this step, because the import discards them. If they are added, they need a separate permission. The steering link alone must never reveal them.

**State.** One database row per stage session holds the slide, black screen, stopwatch start and a revision number. Devices send the desired slide, never "next", so two people pressing at the same moment advance only one slide. The last change wins.

**Transport.** Devices ask for the state every 500 ms. A device applies its own input immediately and ignores older revisions. If the network fails, the stage page keeps working locally and shows a small indicator. After reconnecting, it takes over the current state.

## Alternatives

- **Clicker or keyboard only:** already covers one speaker near the laptop and needs no server. It stays supported, but offers no preview and no second person.
- **Server-sent events or WebSocket:** faster than polling, but permanently occupy workers or require an asynchronous server. Reconsider if 500 ms is too slow on stage.
- **Direct connection between the devices (WebRTC):** low delay, but still needs a server for setup and often a relay in conference networks.
- **`BroadcastChannel` in the browser:** simple, but only connects windows on the same device. Suitable for a later presenter view on the laptop.
- **Remote only with a Fediverse account:** clearer responsibility, but a sign-in on a second phone just before the talk is an obstacle. Co-presenters with their own account are a separate question in #29.
- **Separate relay server or the speaker's own tool:** the second server is what we want to get rid of.

## Consequences

- Needs a new table and therefore the `migration` label.
- Three connected devices cause about six small requests per second. The load must be measured on both ways of operation.
- Anyone who photographs the QR code can steer. Show it only on request and hide it when the talk starts; revoking is the remedy.
- The QR code needs a generator: either a small library, which requires agreement as a new dependency, or our own code. Until then, the link is enough.
- Animations and click steps of the original remain unavailable, because the import produces images.

## Verification

Nothing of this has been built in FediStage yet. A throwaway setup showed that a position can be passed through a server in both directions; delay in real networks is untested.

Before acceptance:

- Steer a complete talk with a projector laptop and two phones over a mobile network, in Chrome, Firefox and Safari. Include reload, network loss and two people pressing at once.
- Measure delay, response times and SQLite lock errors with two workers and a running import. Agree on limits beforehand.
- Automated tests cover foreign, expired and revoked keys, withdrawal, outdated revisions, invalid slide numbers, and access to other drafts.

Questions for the review:

- Is a remote without an account acceptable under these limits?
- Is a small QR library acceptable, or should we start with the link?

After approval, an OpenSpec change `add-stage-mode` describes the behaviour.

## Supersession

Decide anew if polling is too slow on stage or loads the server noticeably, or if the audience should follow live.
