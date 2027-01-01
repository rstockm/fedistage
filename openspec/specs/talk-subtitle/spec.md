# talk-subtitle Specification

## Purpose
A talk can carry an optional subtitle that is suggested on upload, shown below the title, included in link previews and announcements, and found by the search.

## Requirements

### Requirement: Optional subtitle of a talk
The presenter SHALL be able to give a talk an optional subtitle of at most 200 characters, in the draft before the first publication and under "Manage" afterwards. It applies to all versions of the talk.

#### Scenario: Entered in the draft
- **WHEN** the presenter enters a subtitle in the draft and publishes
- **THEN** the published talk shows title and subtitle

#### Scenario: Changed after publication
- **WHEN** the presenter changes or empties the subtitle under "Manage"
- **THEN** the talk shows the new value without a new version

#### Scenario: Someone else
- **WHEN** a user who does not own the talk submits a subtitle for it
- **THEN** the request is refused and nothing changes

### Requirement: Suggested subtitle
The import SHALL suggest a subtitle for a new talk from the text set below the title on the first slide, and SHALL leave it empty when no such text stands out clearly. It MUST NOT overwrite a value that is already there.

#### Scenario: Title slide with a second line
- **WHEN** the first slide has a large title and one smaller, clearly leading line below it
- **THEN** the draft shows that line as subtitle, editable before publication

#### Scenario: No clear candidate
- **WHEN** the text below the title is running text, a date or an address, or there is none
- **THEN** the subtitle stays empty

### Requirement: Title and subtitle hierarchy
Where a talk title is shown as content (player, gallery cards, search hits, the presenter's talk list, slides and conversation pages), a subtitle SHALL follow the title in smaller, muted type. A talk without subtitle SHALL look as before.

#### Scenario: Gallery card
- **WHEN** a talk with subtitle is listed
- **THEN** its card shows the title and below it the subtitle

### Requirement: Subtitle outside the page
A subtitle SHALL lead the link preview description of the talk, SHALL be part of the suggested announcement text below the title, and SHALL be found by the slide search on the first slide.

#### Scenario: Search
- **WHEN** a visitor searches for a word that only the subtitle contains
- **THEN** the first slide of the talk is a hit, also after the subtitle was changed under "Manage"
