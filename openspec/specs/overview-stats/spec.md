# overview-stats Specification

## Purpose

Show on the overview which talks get reactions in the Fediverse.

## Requirements

### Requirement: Reactions on talk cards
A talk card SHALL show likes, boosts and comments of the announcement as icons with numbers beside the slide count. Numbers that are zero or unknown MUST be left out.

#### Scenario: Some reactions
- **WHEN** a talk has two likes and no boosts or comments
- **THEN** its card shows only the likes

#### Scenario: Not announced or unreachable
- **WHEN** a talk has no announcement or its server does not answer
- **THEN** the card shows the slide count only
