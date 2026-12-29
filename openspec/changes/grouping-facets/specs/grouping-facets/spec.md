# Spec Delta

## Purpose

See all groups of the overview at once and jump to one.

## ADDED Requirements

### Requirement: Selection window
The chosen grouping SHALL have a tab that unrolls a window with one capsule per shown group and pushes the results down. A second use of the tab or the chosen grouping, or Escape, MUST close it. It SHALL stay open when the grouping changes.

#### Scenario: Jump
- **WHEN** a visitor chooses a capsule
- **THEN** the page scrolls to the strip of that group and marks it briefly

#### Scenario: Search and filters
- **WHEN** a search or filter is active
- **THEN** the window lists only the shown groups with their shown talks

#### Scenario: Without JavaScript
- **WHEN** scripts are off
- **THEN** there is no tab and the grouped results are unchanged

### Requirement: Capsule content
A capsule SHALL show the name, the sum of interactions, the number of talks and the first slide of the group's latest talk, with layers behind it if there are more talks. A person's capsule SHALL show their picture, or initials if none is known.

#### Scenario: Several talks
- **WHEN** a person has three talks
- **THEN** the capsule shows the newest first slide as a pile and "3 Vorträge"

### Requirement: Order
Years SHALL be ordered newest first, other groups by interactions, then by number of talks. The group without event or tag MUST come last.

#### Scenario: Popular event
- **WHEN** an older event has more interactions than a newer one
- **THEN** its capsule comes first while the results keep their order

### Requirement: Collected numbers
Opening the overview MUST NOT contact other servers for the window. The worker SHALL refresh each number and picture about hourly and keep the last value when a server fails.

#### Scenario: Server down
- **WHEN** a home server is unreachable at refresh time
- **THEN** the previous number stays and the page loads as usual
