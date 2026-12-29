# upload-wizard Specification

## Purpose

Get a presenter from a file to a checked private draft with as little typing as possible.

## Requirements

### Requirement: The first step takes only the file
The form for a new talk or a new version SHALL ask for nothing but the file and SHALL accept it by choosing or by dropping it. It MUST be usable with the keyboard and without JavaScript. The accepted types (PDF, PPTX, ODP, Keynote) and the size limit stay as they are.

#### Scenario: Drop a file
- **WHEN** Lea drops her PDF on the drop area
- **THEN** the transfer starts with its progress shown, and she arrives at the private preview

#### Scenario: Click the drop area
- **WHEN** Lea clicks anywhere in the drop area
- **THEN** the file picker opens

#### Scenario: Choose with the keyboard
- **WHEN** Lea reaches the drop area with the keyboard and chooses a file
- **THEN** the same happens, and the page had told her that choosing a file starts the transfer

#### Scenario: Without JavaScript
- **WHEN** JavaScript is off
- **THEN** Lea chooses a file in an ordinary file field and submits it with a button

#### Scenario: Unsuitable file
- **WHEN** Lea drops a file of another type, a file over 100 MiB or several files at once
- **THEN** she gets a message, stays on the form and no draft is created

### Requirement: Suggestions from the file
For a talk that has never been published, the system SHALL fill title, language, date, event, description and tags from the file where it finds them, and SHALL say on the preview that these values need checking. A value that is not found SHALL stay empty; the title then comes from the file name. The system MUST NOT contact other servers for this and MUST NOT overwrite values that already exist.

#### Scenario: Title page
- **WHEN** the first slide shows "Licht über dem Hackspace" in the largest type and below it "25. März 2025"
- **THEN** the preview has this title and this date

#### Scenario: Range of days
- **WHEN** the first slide says "12.–14. März 2025"
- **THEN** only month and year are filled in

#### Scenario: No clear date
- **WHEN** the first slide shows no date with at least month and year, or several different ones
- **THEN** the date fields stay empty, whatever creation date the file carries

#### Scenario: Known event
- **WHEN** the first slide names an event that a published talk or one of Lea's own talks already has
- **THEN** that event is filled in

#### Scenario: Event of someone else's draft
- **WHEN** the only talk with that event is another person's unpublished draft
- **THEN** the event stays empty

#### Scenario: Nothing to find
- **WHEN** the slides are pictures without text and the file has no subject or keywords
- **THEN** the title comes from the file name, the other details stay empty and the upload succeeds

#### Scenario: Reading the details fails
- **WHEN** the file leads to an error or an unusable result while details are read
- **THEN** the slides are processed as usual

#### Scenario: Hostile values
- **WHEN** the file contains HTML, very long text or an impossible date as a detail
- **THEN** text appears as plain text within the usual length limits and the impossible date is dropped

### Requirement: The presenter decides
The private preview SHALL let the owner change every suggested value, including the language, before publishing. No suggestion MUST become public unless the owner publishes the draft.

#### Scenario: Correct and publish
- **WHEN** Lea changes the suggested title, clears the date and publishes
- **THEN** the talk shows her title and no talk date

#### Scenario: Change the language
- **WHEN** the suggested language is wrong and Lea selects the other one
- **THEN** the saved and published version has her language

### Requirement: New version keeps what is known
A new version of an existing talk SHALL start with the title and language of the published version, or else of the latest processed draft. Without either, they are suggested as for a first upload. The details of a published talk MUST NOT be changed by an upload.

#### Scenario: PDF instead of Keynote
- **WHEN** Lea replaces the Keynote file of an unpublished draft with a PDF
- **THEN** the new draft keeps title, language and details

#### Scenario: Corrected slides
- **WHEN** Lea uploads a corrected file for her published talk, whose first slide has a different heading
- **THEN** the draft has the title and language of the published version, and event, date, description and tags are unchanged

### Requirement: Progress shows the slides
While a file is processed, the private preview SHALL show the number of finished slides and the newest finished slide beside the progress bar. Only the owner MUST get these pictures.

#### Scenario: Watching the import
- **WHEN** 12 of 20 slides are finished
- **THEN** Lea sees "12 of 20" and the twelfth slide

### Requirement: Entering details is easy
With JavaScript, the talk date SHALL be picked from years, months and days or typed, in the precision known. Event and tags SHALL be searchable among those in use on published talks and on the owner's own talks, and new values MUST remain possible. Without JavaScript the plain fields SHALL work.

#### Scenario: Only the year is known
- **WHEN** Lea picks 2019 and stops there
- **THEN** the talk has the year 2019 without month or day

#### Scenario: Existing event
- **WHEN** Lea types a part of an event already in use
- **THEN** she can pick it from the list

#### Scenario: Another person's draft
- **WHEN** an event or tag exists only on someone else's unpublished draft
- **THEN** it is not offered
