## ADDED Requirements

### Requirement: Processing can be cancelled

While a file is waiting or being processed, the private preview SHALL offer to cancel. Cancelling MUST delete the unpublished version and its files; a talk without another version MUST be deleted with it. Published versions MUST NOT be affected. Only the owner MUST be able to cancel.

#### Scenario: First upload

- **WHEN** the presenter cancels the processing of a new talk
- **THEN** talk, draft and uploaded file are gone.

#### Scenario: New version of a public talk

- **WHEN** the presenter cancels the processing of a new version
- **THEN** only this draft is gone and the published talk is unchanged.
