# Spec Delta

## Purpose

Keep the shared events of an instance tidy.

## ADDED Requirements

### Requirement: All events for administrators
The administration area SHALL list every event with its number of talks, also those without a public talk. It MUST NOT be visible to others.

#### Scenario: Unused entry
- **WHEN** a typo left an event without talks
- **THEN** an administrator finds it there

#### Scenario: Not an administrator
- **WHEN** someone else opens the address
- **THEN** it answers like a missing page

### Requirement: Merge and delete
Administrators SHALL be able to merge one event into another and to delete an event, each only after confirmation. Talks MUST NOT be deleted by either.

#### Scenario: Double entry
- **WHEN** an administrator merges "Camp" into "Chaos Camp"
- **THEN** all talks name "Chaos Camp" and empty details are filled from "Camp"

#### Scenario: Delete
- **WHEN** an administrator deletes an event
- **THEN** its talks stay without an event
