# Talks and versions

## Purpose

A person can manage several talks and publish a correction without shifting old citations.

## ADDED Requirements

### Requirement: Deliberate publishing and withdrawal

**MUST** – Only the authorized account may publish, correct or withdraw its draft. “My talks” also shows drafts. Profile and search contain only published talks. A personal announcement in the Fediverse requires its own decision.

#### Scenario: First and second talk

- **WHEN** Lea confirms title, language and publication rights after the private preview and later publishes another talk
- **THEN** the audience sees two separate main addresses. A private draft is inaccessible to third parties even via direct link. Uploading creates no personal post.

#### Scenario: Correction

- **WHEN** Lea publishes a new version with an additional page before slide 17
- **THEN** the main address opens v2. Version 1, slide 17 and their conversation assignment remain unchanged.

#### Scenario: Withdrawal

- **WHEN** Lea withdraws the talk
- **THEN** profile and search hits disappear. The previous public addresses including images return `410`. The interface points to the separately managed posts in the Fediverse.
