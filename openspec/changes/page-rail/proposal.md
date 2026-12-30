# A map of the long overview

## Why

The overview of one speaker already runs over twenty screens. Someone looking for the talks of 2009 does not see how much lies where, where they are, or how to get back to the top.

## What Changes

- On a desktop, the heading of the current group stays at the top of the window while scrolling.
- On a desktop, a long grouped overview (also the slide hits of a search) shows a miniature of the list in the right margin: one mark per entry, one line per row, the part in the window lit.
- On hover or keyboard focus it opens with group names; a click jumps; "to the top" comes first.

Non-goals: phones and tablets (a later change), dragging, pages without groups, replacing the selection window.

## Capabilities

### New Capabilities

- `page-rail`: orientation and jumps within the grouped overview.

### Modified Capabilities

None.

## Impact

One template partial, script and style. No server logic, no migration, no new dependency.
