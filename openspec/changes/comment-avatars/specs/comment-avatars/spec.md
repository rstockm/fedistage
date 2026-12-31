## ADDED Requirements

### Requirement: Profile pictures in the conversation

The system SHALL show each commenter's profile picture, delivered by FediStage itself.

#### Scenario: Comment with picture

- **WHEN** Sam with a profile picture has commented and someone opens the conversation, on a wide screen or a phone held upright
- **THEN** Sam's picture appears next to the comment, loaded from FediStage

#### Scenario: No or unusable picture

- **WHEN** the author has only the placeholder or the picture cannot be fetched
- **THEN** the initial is shown

#### Scenario: Foreign address

- **WHEN** a request for a picture carries no valid signature
- **THEN** the system fetches nothing and answers 404
