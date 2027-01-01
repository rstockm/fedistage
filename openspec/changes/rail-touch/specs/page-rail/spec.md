# Spec Delta

## ADDED Requirements

### Requirement: Grip on touch devices
Where the rail in the margin is not offered, a grouped overview of at least two groups and four window heights SHALL show a grip at an edge while it scrolls. The grip SHALL stand at the height that matches the place in the list, and SHALL disappear when nothing moves.

#### Scenario: Scrolling
- **WHEN** a visitor scrolls on a phone
- **THEN** the grip appears and no content is covered apart from it

#### Scenario: Short list
- **WHEN** the list is shorter than four window heights or has one group
- **THEN** there is no grip

### Requirement: One gesture, two gears
Dragging the grip SHALL open the names and the heat strip. While the finger is at the edge, the names SHALL run along and the group at that place SHALL be marked; while it is on the names, they MUST stand still. The page MUST NOT move before the finger is lifted.

#### Scenario: Fast
- **WHEN** a visitor drags along the edge and lets go
- **THEN** the page shows the start of the group that was marked

#### Scenario: Exact
- **WHEN** a visitor moves from the edge onto the names and lets go on one
- **THEN** the page shows the start of that group

#### Scenario: Called off
- **WHEN** the finger is lifted beyond the names, or the system takes over the gesture
- **THEN** the names close and the page stays where it was

#### Scenario: Back
- **WHEN** a visitor goes back in the browser after a jump
- **THEN** the page shows the earlier spot

### Requirement: Without dragging
Tapping the grip SHALL open the names to scroll and tap, with the current group in view and "to the top" first. A tap beside them, Escape or a second tap on the grip SHALL close them. Each name MUST be at least 44 px high.

#### Scenario: Tapping
- **WHEN** a visitor taps the grip and then a name
- **THEN** the page shows the start of that group and the names close

#### Scenario: Screen reader
- **WHEN** a visitor uses a screen reader or an attached keyboard
- **THEN** the grip can be reached as a button that says whether the names are open

### Requirement: Edge of the thumb
Grip, names and strip SHALL stand at the edge nearer to where the finger went down to scroll, mirrored at the left one. A finger in the middle fifth of the window, a tap, a sideways swipe and a gesture on the grip or the names MUST NOT change the edge. Without touch they SHALL stand at the right edge. The names SHALL take no more width than they need.

#### Scenario: Left thumb
- **WHEN** a visitor scrolls with a finger near the left edge
- **THEN** the grip appears at the left edge, and both gears of the drag work from there

#### Scenario: Changing hands
- **WHEN** the visitor then scrolls near the right edge
- **THEN** the grip appears at the right edge

#### Scenario: In the middle
- **WHEN** the visitor scrolls with a finger in the middle
- **THEN** the grip stays at the edge where it was

### Requirement: Current heading on every device
A long grouped overview SHALL keep the heading of the current group at the top of the window on touch devices too.

#### Scenario: Scrolling on
- **WHEN** the next group reaches the top on a phone
- **THEN** its heading pushes the earlier one out
