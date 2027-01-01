# Spec Delta

## ADDED Requirements

### Requirement: Sections within reach
On windows up to 640 px wide the page of a talk SHALL show a bar with its sections at the top once the slide has left the window. The section on show SHALL be marked. Each target MUST be at least 44 px in both directions.

#### Scenario: Jumping
- **WHEN** a visitor taps "Conversation"
- **THEN** the page shows the start of the conversation below the bar

#### Scenario: At the slide
- **WHEN** the slide is fully in the window
- **THEN** there is no bar

#### Scenario: Wider windows
- **WHEN** the window is wider than 640 px
- **THEN** there is no bar

### Requirement: The slide moves into the bar
While the page scrolls, the slide SHALL shrink from its place into the bar, and grow back when the page scrolls the other way. Its size SHALL depend on the scroll position alone, and it MUST NOT cover the controls below it. The bar SHALL show the slide that is currently on show.

#### Scenario: Turning around
- **WHEN** a visitor scrolls half way and back
- **THEN** the slide takes the same places in reverse and ends in its own

#### Scenario: Back to the slide
- **WHEN** a visitor taps the small slide
- **THEN** the page scrolls to the top and the slide grows back

#### Scenario: Reduced motion
- **WHEN** the system asks for reduced motion
- **THEN** the slide scrolls away as usual and the small one appears in the bar without moving
