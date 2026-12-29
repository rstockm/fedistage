# Spec Delta

## Purpose

Show at a glance which talks belong together.

## ADDED Requirements

### Requirement: Groups on the overview
The overview SHALL group the talks by year unless another grouping is chosen: person, event or tag. Each group MUST have a strip with its name and number of talks and MUST start a new row.

#### Scenario: Default
- **WHEN** a visitor opens the overview
- **THEN** the talks stand under their years, newest first

#### Scenario: Several tags
- **WHEN** grouped by tag and a talk has two tags
- **THEN** the talk appears under both

#### Scenario: Missing value
- **WHEN** grouped by event and a talk has none
- **THEN** it appears in a last group for talks without an event

### Requirement: One switch
The overview SHALL offer all groupings in the same switch beside the heading. The choice MUST be part of the address, apply together with the filters and work without JavaScript.

#### Scenario: Share a grouping
- **WHEN** a visitor copies the address of the overview grouped by person
- **THEN** someone else sees the same grouping

#### Scenario: Unknown value
- **WHEN** the address holds an unknown grouping
- **THEN** the overview groups by year

#### Scenario: Switching
- **WHEN** a visitor chooses another grouping with script and motion allowed
- **THEN** the mark of the selection slides to the new choice, and a click leaves no focus ring
