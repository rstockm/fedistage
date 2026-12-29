# Spec Delta

## Purpose

Keep slides, above all their text, sharp at any size.

## ADDED Requirements

### Requirement: Sharp slides while paging
The player and the private preview SHALL show slides from all accepted file types as vector graphics. This MUST work without JavaScript and without a live edition.

#### Scenario: Large screen
- **WHEN** Sam pages through a talk on a high-resolution screen or zooms in
- **THEN** the text of each slide has sharp edges

#### Scenario: Slide without usable vector graphic
- **WHEN** the vector graphic of a slide cannot be made or is larger than 2 MB compressed
- **THEN** this slide appears as PNG and all others stay vector graphics

### Requirement: Pictures for other services
Link cards, image posts and thumbnails SHALL continue to use pixel images.

#### Scenario: Post a slide
- **WHEN** Lea posts a slide as an image
- **THEN** her home server receives a PNG

### Requirement: The presenter decides about covered content
The preview SHALL say that covered or cropped parts can be extracted from vector graphics and SHALL offer to show pictures only. Existing talks MUST NOT be changed without their owner.

#### Scenario: Pictures only
- **WHEN** Lea chooses "Show slides as pictures only"
- **THEN** the vector files of this version are deleted and their addresses answer `404`

#### Scenario: Upgrade an existing talk
- **WHEN** Lea chooses "Show as vector graphics" for a published talk
- **THEN** its slides become sharp once they are ready, and pictures, texts and addresses stay the same

#### Scenario: Upgrade fails
- **WHEN** no vector graphics can be made from the stored file
- **THEN** the pictures stay, and Lea is told so and can try again

### Requirement: Safe delivery
Vector graphics SHALL pass the same visibility check as the pictures and MUST NOT run scripts or load other files, even when opened directly.

#### Scenario: Withdrawal
- **WHEN** Lea withdraws the talk
- **THEN** the addresses of its vector graphics answer `410`
