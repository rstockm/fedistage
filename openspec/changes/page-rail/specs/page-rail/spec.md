# Spec Delta

## Purpose

Show where one is in the long overview and jump from there.

## ADDED Requirements

### Requirement: Map in the margin
On a desktop, a grouped overview of at least two groups and four window heights SHALL show in its right margin one mark per entry, one line per row, and highlight what is in the window. Closed, it MUST NOT cover content.

#### Scenario: Position
- **WHEN** a visitor scrolls
- **THEN** the lit marks follow

#### Scenario: Short or narrow
- **WHEN** the list is short, has one group, or the window is narrow or touch-only
- **THEN** there is no map

#### Scenario: New results
- **WHEN** grouping, filter or search changes without a reload
- **THEN** the map shows the new list

### Requirement: Current heading
On a desktop, the grouped overview SHALL keep the heading of the current group at the top of the window.

#### Scenario: Scrolling on
- **WHEN** the next group reaches the top
- **THEN** its heading pushes the earlier one out

#### Scenario: Jump
- **WHEN** a visitor jumps to a group, also one further up
- **THEN** that group's heading stands at the top and covers none of its entries

### Requirement: Jumping
The map SHALL open with the group names, without numerals beside the marks, on pointer hover or keyboard focus, jump to a group or to the top on activation, and close with Escape or after a click on a name.

#### Scenario: Width
- **WHEN** the map is open
- **THEN** it is no wider than the longest shown name needs, with some room

#### Scenario: Jump and back
- **WHEN** a visitor activates a group and then goes back in the browser
- **THEN** the page first shows the group and then the earlier spot

#### Scenario: Keyboard
- **WHEN** the map has the focus and an arrow key is pressed
- **THEN** the focus moves to the neighbouring entry

#### Scenario: Many groups
- **WHEN** a visitor points at a group
- **THEN** its name is marked, and the names above and below it stay visible
