# Design

## Context

`setupRail` (`static/app.js`) gives every row of cards 8 px and every group 16 px more, and squeezes both when the window is low. There is no lower end: at 900 px height, 25 years hold about 800 talks before the pitch falls below 3 px; grouped by people, about 85 people with two talks each. The rail also reads the position of every row on every scroll.

Mockup: [`mockup/index.html`](mockup/index.html), a click model with made-up talks and the real stylesheet; open the file in the browser. Picture: [`mockup/stages.png`](mockup/stages.png), from the left: today, heat strip closed, pointing at the strip, second gear on the strip, second gear on the names.

## Goals / Non-Goals

**Goals:** every group can be hit deliberately, whatever the size; no change while today's marks fit.

**Non-Goals:** see the proposal.

## Decisions

**Three stages, chosen in `layout()` from the room alone.** `room` is the window height less 120 px.

| Stage | Condition | Closed | Open |
|---|---|---|---|
| 1 Marks | pitch ≥ 3 px with every group at least 18 px high | as today | every name |
| 2 Heat strip | otherwise, and groups × 18 px ≤ room | strip and marker | every name; click on a name = group, on the strip = place |
| 3 Second gear | otherwise | strip and marker | section of the names at 24 px beside the strip |

No stage leaves out names or hides neighbours: thinned names and gaps around the one aimed at, as in the first version of the rail, were removed after use. Stage 2 comes before stage 3 because years, the default, keep all their names even with 5000 talks.

**The strip is not to scale.** A strip to scale would be evenly bright, since every row holds up to four cards, and small groups would vanish. So the height of a group grows with the root of its rows (in stage 2 on top of 18 px), and brightness carries the number. Within a group the scale is even.

**Grey strip, amber marker.** The accent marks selection (style guide, section 1); a coloured scale would compete with the slides. The marker is wider than the strip and at least 4 px high. One 2 px line every 3 px keeps the look of the marks. Drawn on one canvas instead of one element per talk.

**The gear changes with the pointer's side.** On the strip, the name of the place lies beside the pointer and the section runs along. On the names it stands still, so targets do not flee. A wedge shows which part of the strip the section spreads out. Rejected:
- Fisheye enlargement: the targets move while one aims at them.
- Only thinned names (as today): with 500 groups most would never show, and their targets are 1–2 px.
- A search field in the rail: header search and selection window already do that.

**Groups only.** The first version also led to single talks: the strip named the talk at the pointer and jumped to its row. In use this was needless complication and was removed again; the click model still shows it.

**The marked group is the one that is opened.** Browsers round click positions to whole pixels but not moves, so with several groups per pixel the click takes the group last marked.

**Places are read once** in `layout()` and searched by halving on scroll. `ResizeObserver` already calls `layout()` when a slide carpet opens or the selection window moves the list.

**History:** names stay fragment links, and the strip presses them, so that "back" returns as it does today.

**Leaving the strip.** While the pointer moves mainly to the left, the names already stand still; otherwise a slanted way over would shift them.

**Keyboard:** one tab stop and arrow keys as today; from stage 2 on, Page Up and Page Down move by ten names. The strip is for the pointer only; every group is reachable through its name.

**Permissions, data flow, failure:** unchanged. Everything comes from the list on the page; without script there is no rail. No ADR is affected.

## Verification

In the click model at 1440 × 900 with 1000 and 5000 talks (24 to 692 groups): 104 of 104 names and, after the correction above, 80 of 80 clicks on the strip led to the announced target; smallest name target 24 px; below 0.1 ms per scroll event. Keyboard, wheel, "back" and the change between the stages are covered by `tests/smoke.py` with the real script.

## Risks / Trade-offs

- [Length no longer tells the number in stages 2 and 3] → brightness does, and the group strip gives the exact number.
- [Switching stages when a filter shortens the list] → decided only in `layout()`, together with the new list, never while scrolling.
- [The whole overview is one page] → not solved here, see below.

## Measured before the change

With made-up talks on `origin/main` (7be4e7c), 1440 × 900: the pitch of the marks falls below 1.5 px at 200 talks by tag, 1000 by person and 3000 by year. The rail's scroll handler took 11 ms (median) with 3000 talks by tag.

The page itself sets the next limit, not the rail: 3000 talks are 3 to 6 MB of HTML (213 to 457 kB compressed), about 1 s on the server and up to 90 000 elements. That needs a change of its own (cards rendered or laid out in parts, a stored slide count); places in `measure()` then have to be reconsidered.
