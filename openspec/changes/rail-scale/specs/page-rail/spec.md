# Spec Delta

## ADDED Requirements

### Requirement: Marks as long as they fit
The rail SHALL keep one mark per entry as long as the rows of marks can be told apart in the height of the window while every group has at least 18 px for its name. It SHALL decide this anew when the list or the window changes.

#### Scenario: Room is enough
- **WHEN** all rows of marks fit at a pitch of at least 3 px and every name fits
- **THEN** there is one mark per entry and every group shows its name when the rail is open

#### Scenario: Window grows or a filter shortens the list
- **WHEN** the marks fit again
- **THEN** the rail returns to them without a reload

### Requirement: Heat strip
When the marks do not fit, the rail SHALL show a strip whose brightness rises with the number of entries on each stretch, and a marker for the part in the window that differs from the strip in shape as well as in colour. The names beside the strip SHALL follow its brightness and MUST keep a contrast of at least 4.5 : 1.

#### Scenario: All names fit
- **WHEN** the marks do not fit but every group can have 18 px
- **THEN** every group has at least 18 px, shows its name when the rail is open, and no name is left out

#### Scenario: Position
- **WHEN** a visitor scrolls within a large group
- **THEN** the marker moves on within the stretch of that group

### Requirement: Names lead to groups, and so does the strip
With the heat strip, activating a name or the stretch of its group on the strip SHALL jump to the start of that group. The rail SHALL show the names of groups only, no single talks.

#### Scenario: Middle of a large year
- **WHEN** a visitor points at the strip in the middle of a year with 300 talks and clicks
- **THEN** the name of that year is marked beforehand, and the page shows its start

#### Scenario: Back
- **WHEN** the visitor then goes back in the browser
- **THEN** the page shows the earlier spot

### Requirement: Second gear for names
When not even the names fit, the open rail SHALL show a section of them at 24 px each. The section SHALL follow the pointer along the strip, and MUST stand still while the pointer is on the names.

#### Scenario: From fast to precise
- **WHEN** a visitor points at a place on the strip and moves on to the names
- **THEN** the group of that place and its neighbours lie beside the pointer and do not move

#### Scenario: Further on
- **WHEN** the visitor turns the wheel over the names
- **THEN** the section moves on and the page does not

#### Scenario: Every group within reach
- **WHEN** there are several hundred groups, among them some with a single talk
- **THEN** each of them can be aimed at and activated with a target at least 24 px high

#### Scenario: Keyboard
- **WHEN** the second gear is on and the focus moves through the groups with the arrow keys, Page Up, Page Down, Home or End
- **THEN** the section follows, so that the focused name is always visible

### Requirement: Smooth with thousands of entries
Scrolling MUST NOT read the position of every row from the page.

#### Scenario: Five thousand talks
- **WHEN** a visitor scrolls a list of 5000 talks
- **THEN** the median work of the rail per scroll event stays below 2 ms on the test machine
