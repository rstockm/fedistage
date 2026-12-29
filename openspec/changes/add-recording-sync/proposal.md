## Why

Lea's talk "Licht über dem Hackspace" was recorded and is on media.ccc.de. Robin reads slide 18 on FediStage and wants to hear what Lea said about it. Today he has to search a 40-minute video for the spot.

[#36](https://github.com/rstockm/fedistage/issues/36) proposes linking a talk to its recording. This change builds on that link and adds the time at which each slide was shown.

## What Changes

- Lea asks for a suggestion under "Verwalten". FediStage compares her slides with the preview thumbnails that media.ccc.de already offers and suggests a start time for each slide.
- She checks the suggestion, corrects it and releases it. She can also enter all times by hand or paste a list, for example from a tool on her own computer.
- Each slide then shows "Ansehen ab 12:43", a link to that spot in the recording.
- Optional last step, to be decided separately: listen to the recording next to the slides, which turn by themselves.

Non-goals: hosting or converting video, downloading videos to the server, subtitles and transcripts, automatic times on the server for PeerTube or for recordings that never show the slides full screen (a pasted list works for both), live synchronisation.

## Capabilities

### New Capabilities

- `recording-sync`: start times of slides in a linked recording, entered, pasted or suggested automatically, and released by the owner.

### Modified Capabilities

None (`openspec/specs/` is still empty).

## Impact

One new table (`migration` label), a new module for matching, a job in the existing import worker, forms under "Verwalten", a link in the player, translations, `docs/schnittstellen.md`, README. FediStage would contact media.ccc.de from the server.

Implementation starts only after #36 is agreed and its link exists. Listening inside FediStage goes beyond #36, which rules out an embedded player, and therefore needs its own approval.
