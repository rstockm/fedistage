# Spec Delta

## Purpose

Let a presenter publish a Keynote talk without exporting it first, and without revealing what Keynote would not show.

## ADDED Requirements

### Requirement: Keynote files are imported
The system SHALL accept `.key` files saved as a single file by Keynote 6 or newer and SHALL process them in isolation like the other formats. The number of slides MUST equal the number of slides Keynote would present.

#### Scenario: Upload a Keynote file
- **WHEN** Lea uploads her `.key` file
- **THEN** she gets a private preview with every presented slide once, in presentation order

#### Scenario: Media file with an unusual name
- **WHEN** an image in the file has a colon or non-ASCII characters in its name
- **THEN** the import succeeds

### Requirement: Hidden content stays private
Skipped slides, switched-off title and text boxes and presenter notes MUST NOT appear in images or reading text.

#### Scenario: Skipped slide and hidden title
- **WHEN** Lea's file has a skipped slide, a slide with a switched-off title and presenter notes
- **THEN** none of this content is in the preview

#### Scenario: Cannot tell what is private
- **WHEN** the file structure does not say which slides are presented, or the result has another number of slides
- **THEN** the import fails, nothing is shown and Lea is asked to upload a PDF export

### Requirement: Cut-away parts of images stay private
The system SHALL show a cropped or cut-out image only with its visible part. Where it cannot do that safely, it MUST replace the whole image with a grey area.

#### Scenario: Cropped image
- **WHEN** Lea cropped a name out of a screenshot in Keynote
- **THEN** the name is not in any image of the preview

#### Scenario: Rotated mask or unreadable format
- **WHEN** a masked image cannot be cut safely
- **THEN** its place is grey

### Requirement: Unsupported and damaged files are rejected
The system MUST reject files it cannot process and SHALL tell the presenter what to do.

#### Scenario: Old or package format
- **WHEN** the file is a zip without the Keynote 6 index
- **THEN** Lea is asked to save it again in a current Keynote or upload a PDF export

#### Scenario: Damaged or protected file
- **WHEN** the file cannot be read
- **THEN** the import fails without slides or images

### Requirement: The preview names the limit
The private preview of a Keynote upload SHALL say that the rendering is an approximation and SHALL offer to upload a PDF for the same talk.

#### Scenario: Layout differs
- **WHEN** Lea sees that a slide looks different from Keynote
- **THEN** she can upload a PDF export directly from the preview, and the new draft belongs to the same talk
