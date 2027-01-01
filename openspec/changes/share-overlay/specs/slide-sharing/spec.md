## ADDED Requirements

### Requirement: Share at the stage

The player SHALL offer beside full screen a button that opens the sharing of the current slide
without scrolling, also in full screen.

#### Scenario: Open and close
- **WHEN** the button is pressed
- **THEN** a panel shows the permanent link, copying it and its QR code; Escape or a click beside it closes it

#### Scenario: Keys while open
- **WHEN** the panel is open and an arrow key is pressed
- **THEN** the slide does not change

#### Scenario: Paging
- **WHEN** another slide is shown
- **THEN** the panel names the link and code of that slide

### Requirement: QR code

Every place that shares a slide SHALL show a QR code of its permanent link, which MUST be
showable large and savable as PNG. The code MUST NOT be available for a withdrawn talk or a draft.

#### Scenario: Scan from the screen
- **WHEN** the code is tapped
- **THEN** it fills the window on white ground, and another tap closes it
