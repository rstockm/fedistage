# 0016: All icons of the card foot turn upside down when it opens

- Status: accepted
- Date: 2026-12-29
- Deciders: Ralf Stockmann

## Context and problem

The foot of a talk card shows the slide count (left), an arrow (middle) and icons for likes, boosts and comments (right). It opens all slides of the talk. The style rule `.talk.open .pile svg` turns not only the arrow but also the statistic icons, which looks like a side effect and invites a "fix".

## Options

- Turn every icon of the foot: the whole foot reacts to opening.
- Turn only the arrow: the usual disclosure pattern, statistic icons stay upright.

## Decision

Every icon of the foot turns by 180 degrees while the talk is open. This is intended and must be kept. Numbers and text stay upright.

## Consequences

- Positive: a playful, clearly visible open state.
- Negative: heart, boost and comment icons are upside down while open. Icons added to the foot turn as well.

## Verification

`make smoke` checks every icon of an open card foot.

## Links

`static/app.css`, `docs/styleguide.md` (Gallery), ADR 0007.
