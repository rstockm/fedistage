# talk-corrections Specification

## Purpose
Presenters can correct title, language and image descriptions of a published talk without uploading a new version, while slides, links and older versions stay as they were.

## Requirements

### Requirement: Correct title and language after publication
The presenter SHALL be able to change title and slide language of the current version under "Manage". The change SHALL apply without a new version, and number, slides and addresses MUST stay the same.

#### Scenario: Typo in the title
- **WHEN** the presenter corrects the title under "Manage" and saves
- **THEN** the talk shows the new title at the same address, and no version was added

#### Scenario: Empty title
- **WHEN** the presenter submits an empty title
- **THEN** the previous title stays

#### Scenario: Older versions
- **WHEN** a talk has two published versions and the title is corrected
- **THEN** version 2 shows the new title and version 1 keeps its own

#### Scenario: Someone else
- **WHEN** a user who does not own the talk submits a correction
- **THEN** the request is refused and nothing changes

### Requirement: Correct image descriptions after publication
The presenter SHALL be able to change the image description of each slide of the current version under "Manage". Reading text and images MUST NOT change.

#### Scenario: Description added later
- **WHEN** the presenter adds a description for slide 3 and saves
- **THEN** slide 3 is published with this description, and the other slides are unchanged

### Requirement: Corrections reach the search
A saved correction SHALL be reflected in the slide search immediately.

#### Scenario: Corrected word
- **WHEN** a word in the title is replaced by another that occurs nowhere else in the talk
- **THEN** the search finds the talk by the new word and no longer by the old one

### Requirement: Corrections with several versions in progress
A correction MUST NOT be stored for a version other than the one the form was shown for. An unpublished draft of the talk SHALL take over a corrected title or language if it still has the previous value.

#### Scenario: New version published in another tab
- **WHEN** version 2 is published while the form for version 1 is open, and the form is then saved
- **THEN** nothing is changed and the presenter is asked to check the details again

#### Scenario: Draft with the old title
- **WHEN** a draft of the next version still has the old title and the title is corrected
- **THEN** the draft has the new title too

#### Scenario: Draft with its own title
- **WHEN** the title of the draft was already changed and the published title is corrected
- **THEN** the draft keeps its title
