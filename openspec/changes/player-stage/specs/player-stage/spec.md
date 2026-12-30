## ADDED Requirements

### Requirement: The slide and its controls fit the window

The player SHALL show the current slide and its paging controls without scrolling, with title and
meta data below the stage.

#### Scenario: Desktop and phones
- **WHEN** a slide is opened at 1440×900, 1024×900, 390×844 or 844×390
- **THEN** slide, previous, next and full screen are inside the window

### Requirement: Paging stays on the page

The player SHALL change slides without loading a new page, by buttons, arrow keys, scrubber and
swiping, and the address and slide details MUST follow the slide shown.

#### Scenario: Arrow key
- **WHEN** the right arrow key is pressed
- **THEN** the next slide shows, and address, counter and permalink name it

#### Scenario: Without script
- **WHEN** script is not available
- **THEN** previous and next are links to the slide pages

### Requirement: Full screen

The player SHALL offer a full screen view of the slides, and MUST cover the window instead where the
browser has no element full screen.

#### Scenario: Presenting
- **WHEN** full screen is on
- **THEN** only the slide shows, and remote-control keys page without showing the controls

#### Scenario: Reaching for the controls
- **WHEN** the mouse moves near the bottom edge, or a finger taps the middle
- **THEN** the controls appear, and they leave again when the mouse moves up or after a pause
