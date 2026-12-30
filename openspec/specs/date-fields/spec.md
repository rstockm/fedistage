# date-fields Specification

## Purpose

How dates are entered: one date picker for every date field.

## Requirements

### Requirement: One date picker
Every date field MUST use the date picker and SHALL remain a plain text field without script.

#### Scenario: Editing an event
- **WHEN** a person opens the event form
- **THEN** start and end each offer the date picker, side by side on wide screens

### Requirement: End follows start
The end SHALL take the date of the start when it is empty, equal to the previous start, or before the new start.

#### Scenario: Empty end
- **WHEN** a start date is chosen and no end is set
- **THEN** the end is set to the same date

#### Scenario: Later end
- **WHEN** the start changes and stays before an end that differs from the old start
- **THEN** the end is kept
