# Spec Delta

## Purpose

Find talks or single slides without losing the grouping.

## ADDED Requirements

### Requirement: Talks or slides
A search SHALL show the matching talks, each with its best matching slide as cover and the number of matching slides, unless the slide view is chosen. The choice MUST be part of the address and work without JavaScript.

#### Scenario: Default
- **WHEN** a visitor searches for a word on two slides of one talk
- **THEN** that talk appears once, with a cover that opens the best of these slides

#### Scenario: Slides
- **WHEN** the visitor chooses the slide view
- **THEN** both slides appear with their permalinks

#### Scenario: Many slides
- **WHEN** more than 50 slides match
- **THEN** the slide view shows the best 50 and says how many match

### Requirement: Grouped results
Both views SHALL offer the same groupings as the overview.

#### Scenario: By person
- **WHEN** a visitor groups a search by person
- **THEN** the hits stand under the speakers, and search word, filters and view stay
