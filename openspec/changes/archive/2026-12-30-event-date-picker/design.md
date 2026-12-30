## Context

`static/pickers.js` had one picker bound to the day, month and year fields of a talk.

## Decisions

- Declarative: `input[data-date]` is enhanced; the text field stays the posted value, so the server is unchanged and the form works without script.
- The end follows the start only if it is empty, equal to the old start, or before the new one. Overwriting a later end would lose what was entered.
