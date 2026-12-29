# Design

## Context

Affected ADRs: [0002](../../../docs/adr/0002-service-app.md) (services and dependencies), [0005](../../../docs/adr/0005-folienadressen.md) (slide addresses, withdrawal). No new ADR.

`Talk` already has `date` and `event`, entered by the owner. `apps/fedi/http.py` already fetches addresses entered by users safely: https only, public addresses only, bounded size and time.

What the systems offered on 29 December 2026, without signing in:

| System | Recognised by | Data from |
|---|---|---|
| pretalx | `<meta name="generator" content="pretalx">` and the link to its API with event and talk code | `/<event>/schedule/export/schedule.json`, entry with the same `code` |
| Congress Hub and Fahrplan | address pattern only, for example `events.ccc.de/congress/2026/hub/event/<slug>` | `api.events.ccc.de/congress/2026/schedule.json`, entry with the same `slug` |
| media.ccc.de | address `media.ccc.de/v/<slug>` | `api.media.ccc.de/public/events/<slug>` |
| PeerTube | `<meta property="og:platform" content="PeerTube">` | `/api/v1/videos/<id>` on the same host |

- pretalx and the Hub use the same `schedule.json` format, so one parser is enough. The file of the 40C3 has 3.1 MB.
- `cfp.cccv.de` redirects talk pages of the 40C3 to the Fahrplan. Recognition therefore looks at the page after redirects.
- The Hub API of the 2025 Congress is gone, while its event pages still exist. Title, event and date must therefore be stored here.

## Decisions

### One programme page, one recording

`Publication` has a `role`: `programme` or `recording`. Talk and role together are unique, so the database allows at most one of each. The role follows from the system: pretalx and Hub are programme pages, media.ccc.de and PeerTube are recordings.

The maintainer's rule is about video platforms. We read it as "one recording" and keep the programme page as a second, different link, because it does not compete with the video.

The same address may be linked from different talks. FediStage does not check this.

Rejected: several recordings with one preferred. It needs an order, more interface and a rule for #39, for a case the maintainer finds confusing.

### Data

`Publication`: `talk`, `role`, `system` (`pretalx`, `hub`, `media`, `peertube`), `url`, `ref` (ID in that system), `title`, `event`, `date` (same text format as `Talk.date`), `duration` in seconds (recordings only), `created_at`.

- `ref` is the shared `guid` for pretalx, Hub and media.ccc.de, and the `uuid` for PeerTube.
- For PeerTube, `event` stays empty and `date` is the day of publication, labelled as such.
- The link belongs to the talk, not to a version, like `event` and `date`.
- `Talk.event` and `Talk.date` are not changed by linking.

### With the upload

The upload form of a new talk gets one optional field, "Programmseite oder Aufzeichnung (optional)". One field is enough, because the system decides the role; the second link can be added in the preview.

1. The file is stored and queued first, as today. Only then does the same request look up the address. A wrong address or a slow server can therefore never cost the upload, at worst it delays the next page by the time limit below.
2. If the lookup succeeds, the `Publication` is saved with the draft. The talk is not public yet, so nobody else sees it.
3. The private preview shows the result next to the other details, also while the slides are still being processed. There the owner can remove it, replace it or add the second link.
4. If the lookup fails, the preview says why and keeps the address in the field (in the session) for another try.
5. Publishing the talk is the confirmation. If the owner enters a new address and presses "Veröffentlichen" at once, the preview is shown again with the result first, so that nothing unseen becomes public.

The form for a new version of an existing talk does not have the field, because links belong to the talk.

Rejected: look up before the upload with a button of its own. Without JavaScript the browser would forget the chosen file.

### Later, for a published talk

Under "Verwalten", changes are public at once and therefore need a confirmation:

1. The owner pastes an address and submits it. FediStage fetches the page and then the data, within one request and without a job, exactly as for the upload.
2. A confirmation shows system, host, title, event and date, and the link that would be replaced, if any.
3. On confirmation, the result is saved. It travels through the form signed (`django.core.signing`, bound to the talk, valid for one hour), so it cannot be altered and nothing has to be fetched twice.

Works without JavaScript. Saving and removing go through `publishing.py`, the only place that changes what the public can see.

### Module `eventlink`

`resolve(url, fetch) -> EventInfo`, standard library only, without imports from Django or `apps`. The caller passes in `fetch`. One small function per system. It stays inside this repository; a separate library makes sense once a second project needs it.

### Requests

- Only signed-in people can trigger them, by POST, for a talk they upload or own.
- `http.Response` gets the final `url`. Everything else in `http.py` stays as it is.
- At most one page and one data file, three redirects each, 20 seconds in total. 8 MiB for `schedule.json`, because 4 MiB would soon be too small for a Congress; the existing limit for everything else.
- Every redirect is checked again for https and a public address.
- pretalx and PeerTube: data only from the host of the page after redirects. The address of the API in the page is used for event and code only.
- Hub and media.ccc.de: fixed table in the settings from page address to data address. Each Congress needs a new entry. If the Hub marks its pages later, the pattern can go.
- If a PeerTube video comes from another instance, FediStage asks for its address there instead of following it by itself.

### What visitors see

Two ordinary links under the heading, naming the target host: "Programm · cfp.example" and "Aufzeichnung · fair.tube". Below each, a short line gives the stored title, event and date, so that the information survives if the page vanishes. `rel="noopener noreferrer"`. Nothing is loaded from there before the click, and the Content Security Policy stays as it is.

Pages can claim any title. All values are length-limited and escaped, the link always leads to the host that is shown, and the owner confirms it.

### The owner's own statement

FediStage does not check whether the target page links back. Owners can already add any link as material, and a back link on PeerTube would only show that the channel agrees, not that the speaker does.

## Failure behaviour

- **Lookup fails during the upload:** the draft exists without the link, see above. Publishing without a link is always possible.
- **Slides cannot be processed:** uploading another file creates a new talk, as today, and the address has to be entered again.
- **System not recognised:** message with the supported systems and a pointer to "Material". Nothing is saved, the address stays in the field.
- **Server unreachable, data missing or too large:** message naming the host. An existing link stays.
- **Target page disappears later:** stored title, event and date remain. The owner can remove or replace the link.
- **Talk withdrawn:** the links disappear with the talk page.

## Interface for #39

`add-recording-sync` can rely on this:

- At most one recording per talk, so times need no choice of recording.
- `system`, `ref`, the host of `url` and `duration` are stored.
- Replacing a recording creates a new `Publication` and deletes the old one. Times that belong to it go with it, because they would not fit another recording. Once #39 is built, the confirmation has to say so.

## Alternatives

- **Use "Material" with a label:** no recognition, no ID, no base for #39. Remains the way for all other pages.
- **Only a field for the video address on `Talk`:** smallest, but loses title and event when pages vanish, and the programme page.
- **oEmbed:** gives title and embed code, but no event, date or ID.
- **Read the JSON-LD of the page:** only media.ccc.de has it today. Good later replacement for the Hub pattern.

## Open questions

This draft assumes an answer to each. The maintainer confirms or objects with the review.

1. One programme page in addition to the one recording? Assumed: yes.
2. Is the owner's own statement enough? Assumed: yes.
3. Is the name `Publication` fine for the table, although publishing a version is also called "Publikation"? Assumed: yes. Visitors never see it.

## Verification

Tests with recorded, shortened answers and without network: all four systems, redirect from pretalx to the Fahrplan, unknown page, wrong or missing data, foreign host in the page, non-public address, oversized answer, altered or expired confirmation, foreign account, withdrawn talk. `make check`; `make smoke` for upload with an address, failed lookup during the upload, paste, confirm, replace and remove, with and without JavaScript.
