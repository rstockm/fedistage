## Why

The event form takes start and end as free text, while talks have a date picker.

## What Changes

- Every date field, present and future, uses the date picker.
- Start and end of an event share one row; the end follows the start.

## Capabilities

### New Capabilities

- `date-fields`: how dates are entered.

### Modified Capabilities

None.

## Impact

`static/pickers.js`, `pickers.css`, `app.css`, event and talk templates. No data or server change.
