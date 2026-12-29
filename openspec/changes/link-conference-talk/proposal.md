## Why

Lea gave her talk "Licht über dem Hackspace" at a conference. The programme page has the abstract, a PeerTube instance has the recording, and FediStage has the slides. Robin finds the slides, but nothing leads from there to the recording.

Discussed in [#36](https://github.com/rstockm/fedistage/issues/36).

## What Changes

- Under "Verwalten", Lea pastes the address of the programme page or of the recording. FediStage recognises pretalx, the Congress Hub, media.ccc.de and PeerTube, and shows title, event and date. She checks them and confirms.
- The talk page then shows up to two links: "Programm" and "Aufzeichnung".
- **One recording per talk.** If a talk was uploaded to several video platforms, Lea chooses one. A new address replaces the old one after confirmation.
- **A talk given again is a presentation of its own**, with its own upload and its own links.

Both rules follow the maintainer's [comment in #36](https://github.com/rstockm/fedistage/issues/36#issuecomment-8169412914). They replace the sentence in the issue that a talk can have several links.

Non-goals: embedded player, video hosting, preview pictures from other servers, links to pages of other systems (these fit under "Material"), finding the recording automatically, importing abstract or speakers, times per slide ([#39](https://github.com/rstockm/fedistage/pull/39)).

## Capabilities

### New Capabilities

- `conference-link`: link a talk to its programme page and to one recording, recognised from the pasted address and confirmed by the owner.

### Modified Capabilities

None (`openspec/specs/` is still empty).

## Impact

One new table (`migration` label), a new module `eventlink` without Django, a small addition to `apps/fedi/http.py`, a form under "Verwalten", links on the talk page, translations, `docs/schnittstellen.md`, README. No new dependency. FediStage contacts the server of the pasted address, only when the owner asks for it.

No code before the open questions in `design.md` are answered.
