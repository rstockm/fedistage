# License picker (draft)

Mockup for [#14](https://github.com/rstockm/fedistage/issues/14), as of 1 January 2027. The frame (`frame.html`, `phone.html`) was built as the change [`talk-license`](../../../openspec/changes/archive/2027-01-01-talk-license/); the app is binding, these pages are the drafts. The page uses `static/app.css`, so serve the repository root:

```sh
python3 -m http.server 8791 --bind 127.0.0.1   # then http://localhost:8791/docs/ux/license-picker/
```

`?license=by-nc-4.0` opens the page with that choice; an empty value means “not specified”.

## Variants

| | Idea | Strength | Weakness |
|---|---|---|---|
| **A Construction kit** | Answer questions; the name of the license is put together from its elements | Explains itself without knowledge of Creative Commons | No overview of all licenses, needs JavaScript |
| **B Frame** (recommended) | Every condition closes one side of the slide: name below, commercial use right, changes on top | Openness at a glance, one click, compact | The symbols need the legend below |
| **C Comparison** | One row per license, one column per element | Most precise, easy to compare | Tallest, looks like a table |

B and C are plain radio buttons and can work without script.

## Next step: one frame (`frame.html`)

One slide in the middle, each side a switch: commercial use on top, same license left, changes right, name below. The round switch carries symbol and code, the legend says only what applies now, and the small slide shows the resulting license. SA and ND face each other because they exclude each other; every condition includes BY, and switching BY off leads to CC0. When the license changes, new parts of its name push in and stay gold for about a second; removed parts close their gap (not with reduced motion). Each automatic change is explained below the frame. Every talk has a license: CC BY-SA 4.0 is the preset, there is no “not specified”.

On phones (`phone.html`, up to 640 px) the switches move to the corners, each with its legend right above or below it. To avoid a frame within a frame within a frame, the recessed field is gone and the amber line is the edge of the slide itself; an open side has no line. Every corner closes its quarter of that edge, and the whole quarter of the slide takes the tap. Above stand BY and NC, below SA and ND: the order of the name, with the two that exclude each other side by side.

Below it the picker offers a license besides Creative Commons if one has nearly the same rules and suits slides. After a survey of about 50 licenses this is only the Free Art License 1.3, beside CC BY-SA; for all other choices the field is hidden. See [licenses.md](licenses.md).

## Findings

- The [CC license spectrum](https://commons.wikimedia.org/wiki/File:Creative_commons_license_spectrum.svg) orders from open to closed. We keep the order, not the traffic light colours.
- The [CC chooser](https://creativecommons.org/choose/) asks questions (variant A), [choosealicense.com](https://choosealicense.com/appendix/) compares in a matrix (variant C). The frame is our own idea.
- The symbols are our own: the [CC policy](https://creativecommons.org/policies/) forbids altered versions of the CC icons, and recolouring the element icons is not clearly allowed.

## Data model (draft)

`Version.license` stores a key of `apps/talks/licenses.py`, see the [design](../../../openspec/changes/archive/2027-01-01-talk-license/design.md).

- On `Version`, not on `Talk`: another license for a new version leaves the old one as it is. A new version starts with the license of the previous one.
- Every new talk has a license; the form presets CC BY-SA 4.0. This deviates from #14, which asks for no preselected license.
- The preset of the next upload is the license this account chose last; only the first upload starts with CC BY-SA 4.0. No extra field: it is the license of the newest version among the talks of this account. The form says “Wie bei deinem letzten Upload.” A new version of a talk starts with the license of that talk instead.
- Empty remains possible in the database only for talks from before the field: nobody but the speaker can license them. They show “no license given” until their owner chooses.
- Only the key is stored. Elements, name and link to the license text follow from it.
- “Manage” changes the license of the current version. CC licenses cannot be revoked, hence the notice in the mockup.
