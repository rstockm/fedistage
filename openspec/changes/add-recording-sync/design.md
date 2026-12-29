## Context

Affected ADRs: [ADR-0002](../../../docs/adr/0002-service-app.md) (services and dependencies), [ADR-0004](../../../docs/adr/0004-dokumentimport.md) (import), [ADR-0005](../../../docs/adr/0005-folienadressen.md) (slide addresses, withdrawal).

media.ccc.de publishes, for recordings that have them, small preview images: a WebVTT list with times and JPEG sheets with many images each. Its public API names the list (`thumbnails_url`), the duration and the media files.

### Probe 1: full-screen slides, media.ccc.de

29 December 2026, one real talk: [recording of 42:56 min](https://media.ccc.de/v/eh20-14-ids-warum-integer-eine-schlechte-idee-sind), PDF with 40 pages, throwaway script outside this repository.

| Source | Images | Distance | Download |
|---|---|---|---|
| Existing thumbnails, 160×90 | 1,000 | 2.6 s | about 3.7 MB |
| Key frames of the HD video | 277 | mostly 10 s | 183 MB |
| HD video, one image per second | 2,576 | 1 s | 183 MB |

- Thumbnails and HD video led to the same slide for 98.9 % of the thumbnails. Changes of slide differed by 0.5 s in the median and 1.5 s at most.
- We looked at one frame per section found in the HD video (57 sections) and found no wrong slide. Drawings on the slides, half-built animations and a jump back were recognised.
- Key frames alone are too coarse: only 43 of 109 large picture changes had one close by.
- Matching the thumbnails took 0.8 s on a laptop, using NumPy.
- About 29 % of the recording shows no full-screen slide, almost always the camera. A change of slide during that time is not visible.
- Slides 1 and 3 are identical. Only the order tells them apart, and slide 1 was not assigned.

### Probe 2: mixed layouts, PeerTube

Same day, [recording of 28:53 min](https://fair.tube/w/f9a72f73-77be-4006-aed1-a060bc14ffc5), 44 slides. The slides appear full screen, as picture-in-picture and on the filmed screen; in between there is only the camera. PeerTube offers one storyboard sheet with a picture every 15 s.

| | Storyboard | 360p video, one image per second |
|---|---|---|
| Download | one picture | 70 MB |
| Slides found | 26 of 44 | 37 of 44 |

- The method of probe 1 assumes full-screen slides. Here the slide area had to be found first. Matching image features (SIFT, with OpenCV) found all three areas; we then entered them by hand for the comparison.
- Where the video showed a slide, the storyboard agreed for about 90 % of its pictures. Compared with the video, start times were off by 5.5 s in the median, usually up to 14 s and in one case by 82 s. Slides shown for less than 15 s can be missing altogether.
- The video result is not perfect either: two slides that differ only in small details were taken for a third one for about 25 s. Feature matching told them apart.
- 44 % of the recording was assigned to no slide, mostly the camera.
- Loading the whole video is not necessary: looking closer only where neighbouring storyboard pictures show different slides would cover 34 of the 37 slides with roughly 20 MB. This is calculated from the video result, not built. The server of this recording allows partial downloads and access from other websites.

Two talks do not show how well other recordings work.

## Decisions

### Data

- `Cue`: `publication` (the link from #36), `slide`, `start_ms`, `uncertain`. A slide can have several cues, because speakers jump back. The slide determines the version.
- Also stored per recording and version: state of the suggestion (`queued`, `processing`, `ready`, `failed`) and time of release. Where exactly depends on the final model from #36.
- Cues belong to one version. A new version starts without cues, because its slides may differ.

### List of times

Entering by hand and pasting use the same text field, one line per change of slide: time, space, slide number.

```text
12:43 18
14:05 19
31:20 18
```

This keeps FediStage independent of how the times were found. A tool on the speaker's own computer can handle PeerTube, picture-in-picture and filmed screens without adding video decoding or OpenCV to the server. Such a tool is not part of this change.

### Matching

The suggestion on the server covers only media.ccc.de recordings that show the slides full screen for a good part of the talk. Parts in picture-in-picture count as "no slide".


1. Fetch the event from the API, then the thumbnail list and its sheets.
2. Reduce slides to the size of the thumbnails. Compare only what differs from the background, otherwise mostly white slides all look alike. Measure in both directions: how much of the slide is in the frame (low during animations) and how much of the frame is on the slide (low with drawings).
3. Find the cheapest sequence over the whole talk (Viterbi). Staying and paging forward are cheap, skipping and jumping back cost more. "No slide" is a state of its own.
4. If a different slide follows after a camera shot, the previous slide stays until then and the new cue is marked uncertain. Slides with an identical picture are also marked.

The probe added 1 s to the times in the list, because the pictures matched the video best there. Whether this applies to other recordings has to be measured.

Pillow is already in use. NumPy would be a new dependency and needs agreement; task 1.3 first checks whether Pillow alone is fast enough.

### Data flow and permissions

- Only the owner can start a suggestion, change cues and release them. Visitors see released cues only.
- The job runs in the existing worker (`run_imports`), after waiting imports. No new service.
- Requests use `apps/fedi/http.py`. Allowed hosts are fixed: `api.media.ccc.de` and `static.media.ccc.de`. Addresses in API answers and in the thumbnail list are checked against them. No redirects.
- Limits for number and size of the sheets, picture dimensions, number of cues and total time. Pictures are opened as JPEG only and deleted after matching.
- Slides are compared locally. Neither slides nor drafts are sent to media.ccc.de.

### Showing the time

"Ansehen ab 12:43" is an ordinary link to the page of the recording, with `#t=763` on media.ccc.de and `?start=12m43s` on PeerTube. It works without JavaScript and loads nothing from other servers before the click. With several cues, all times are listed.

### Optional: listen next to the slides

Only if approved separately. The browser would load the audio directly from the CCC, after a click and with a note, because the CCC then sees the visitor's IP address.

- The Content Security Policy needs `media-src` on player pages. `cdn.media.ccc.de` redirects to changing mirrors. The two we saw were below `media.ccc.de`; whether all are is unknown.
- The player currently loads a new page per slide, which would interrupt the sound. Slides would have to change by script, with addresses staying as they are.
- During camera shots and on empty slides, the previous picture stays.

## Failure behaviour

- **No thumbnails, or media.ccc.de unreachable:** clear message, entering times by hand still works. No automatic endless repetition.
- **Slides do not fit the recording:** if most of the talk is "no slide", no suggestion is offered.
- **Recording deleted or moved later:** the link leads nowhere. The owner can remove link and cues.
- **Talk withdrawn:** cues disappear with the slides.

## Alternatives

- **Download and decode the video on the server:** more precise, but needs `ffmpeg`, 183 MB instead of 4 MB and opens a complex format from outside. Not needed for jumping to a spot.
- **Storyboard plus parts of the video, for PeerTube:** technically possible, see probe 2, also in the browser of the owner instead of on the server. Needs recognition of the slide area and tests with other instances. Can follow later; the pasted list does not depend on it.
- **Only by hand:** simplest and always available, but 40 slides are tedious. Remains the fallback and the first step.
- **Subtitles instead of pictures:** often missing. For the probe talk, media.ccc.de lists a subtitle file that answers 404.
- **Record times while presenting:** exact, and possible later with the stage mode ([ADR-0012, draft](https://github.com/rstockm/fedistage/pull/31)). Does not help with existing recordings.

## Open questions

1. Should FediStage contact media.ccc.de from the server at all?
2. Is NumPy acceptable if Pillow alone is too slow?
3. Is listening inside FediStage wanted, or are links enough?

## Verification

Tests with generated slides and thumbnails, no real recordings and no network: animation, drawing, camera, jump back, identical slides, picture-in-picture, foreign host, oversized pictures, faulty lists. `make check`, `make smoke` for checking and releasing. Before release, a probe with at least five further recordings in different layouts.
