# Spec Delta

## ADDED Requirements

### Requirement: Small pictures in the player
The player SHALL load pictures inside vector graphics, and slides without a vector graphic, in a compact format whenever that is smaller. Heavy JPEGs MAY lose a little quality and resolution. Text and shapes of vector graphics MUST stay vectors. Masks MUST NOT lose precision.

#### Scenario: Photo as background
- **WHEN** a slide with text over a photo is imported
- **THEN** its vector graphic holds the photo as WebP and the text as shapes

#### Scenario: Heavy JPEG
- **WHEN** a slide holds an RGB JPEG above 150 kB that WebP at quality 80 and at most 1920 pixels at least halves
- **THEN** its vector graphic holds the WebP, filling the same place

#### Scenario: Slide without a vector graphic
- **WHEN** the player shows such a slide
- **THEN** it loads a WebP picture of the same size in pixels

#### Scenario: Cards and posts
- **WHEN** a slide is posted or its link card is requested
- **THEN** the PNG is used as before

### Requirement: Existing talks
Vector graphics of published talks made before this change SHALL be made again once from the stored file, without an action by the owner. If that fails, the earlier ones MUST stay. Talks shown as pictures only MUST stay so.

#### Scenario: After the update
- **WHEN** the import worker starts for the first time after the update
- **THEN** it makes the vector graphics of published talks again, after waiting uploads

#### Scenario: Failure
- **WHEN** the stored file can no longer be converted
- **THEN** the talk keeps its earlier graphics, and it is not tried again at every start
