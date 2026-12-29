## Why

A wrong file could not be stopped: the presenter had to wait until it was processed. The "Refresh" button beside the progress had no purpose, since the page updates itself.

## What Changes

- "Cancel" on the processing view deletes the draft and the uploaded file.
- "Refresh" is only shown without JavaScript.

## Capabilities

### Modified Capabilities

- `upload-wizard`: processing can be cancelled.

## Impact

One new POST route, the import worker stops between steps. No model change or migration.
