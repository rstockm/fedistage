## ADDED Requirements

### Requirement: Two hit areas per talk
The overview SHALL offer for every talk the detail view through its cover and a thumbnail preview through the slide pile, without controls on the slide image.

#### Scenario: Unroll all slides
- **WHEN** a visitor activates the slide pile
- **THEN** the rows below move down and thumbnails of all slides fill the space
- **AND** activating a thumbnail opens that slide

#### Scenario: Close again
- **WHEN** a visitor activates the pile again, presses Escape or opens another pile
- **THEN** the carpet closes

#### Scenario: Without script
- **WHEN** a visitor without JavaScript activates the pile
- **THEN** a page with all thumbnails opens

#### Scenario: Withdrawn talk
- **WHEN** the talk is withdrawn
- **THEN** the thumbnail addresses answer 410
