# Continue with your own account

## Purpose

People can read anonymously and use their existing identity for the chosen task.

## ADDED Requirements

### Requirement: One field and return to the task

**MUST** – One field accepts a Fediverse address or profile link. With an existing session on a supported home service, one visit is enough to authorize the chosen permissions. FediStage checks origin and identity, asks for no password and creates its own account only for talk management.

#### Scenario: First upload

- **WHEN** Lea chooses “Upload”, pastes their profile and confirms the identity at the home service
- **THEN** Lea sees their address and a primary action “Upload your first talk”. Lea has not granted write permissions.

#### Scenario: Reply as a guest

- **WHEN** Sam authorizes the direct reply in the player with their own account
- **THEN** slide, replied-to post and text are kept. There is no registration and only the deliberate submission publishes anything.

#### Scenario: Cancellation or wrong identity

- **WHEN** authorization is cancelled or an account other than the expected one comes back
- **THEN** no access arises and nothing is sent. The slide remains publicly readable.
