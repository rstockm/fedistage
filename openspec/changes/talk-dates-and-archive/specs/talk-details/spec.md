# Spec Delta

## Purpose

Let presenters describe a talk in their own words, and let visitors find it by description, tags and event.

## ADDED Requirements

### Requirement: Description and tags
The owner SHALL be able to give a talk a description of up to 5,000 characters and tags of up to 500 characters in total. Both MUST be optional and MUST be shown as plain text without executing or rendering markup.

#### Scenario: Talk with description
- **WHEN** a visitor opens a talk with description and tags
- **THEN** the talk page shows both, and each tag leads to the overview filtered by that tag

#### Scenario: Nothing entered
- **WHEN** a talk has no description, tags, event or origin
- **THEN** the talk page shows no empty section for them

#### Scenario: Markup in the description
- **WHEN** a description contains `<script>` or other HTML
- **THEN** the characters appear as text

### Requirement: Search by details
Search SHALL find published talks by event, description and tags. Such a hit MUST open the first slide. Drafts and withdrawn talks MUST NOT be found.

#### Scenario: Search for an event
- **WHEN** a visitor searches for "Bibliothekskongress" and the word occurs only in the event of a talk
- **THEN** the talk appears once, with its first slide

#### Scenario: Changed details
- **WHEN** the owner removes a tag from a published talk
- **THEN** the search for this tag no longer finds the talk
