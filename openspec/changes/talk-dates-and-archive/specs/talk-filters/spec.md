# Spec Delta

## Purpose

Let visitors narrow down the published talks by time, person, event, tag, language and participation, and see the effect at once.

## ADDED Requirements

### Requirement: Filter area in the header
The search field SHALL offer a button that opens a filter area below it. The area MUST push the page down instead of covering it. On pages other than the overview, the button SHALL lead to the overview with the area open.

#### Scenario: Open and close
- **WHEN** a visitor activates the button on the overview
- **THEN** the area unfolds, the talks move down, and a second activation closes it without losing the chosen filters

#### Scenario: Area is closed with active filters
- **WHEN** two filters are active and the area is closed
- **THEN** the button shows the number 2

### Requirement: Filters from the data of the talks
The area SHALL offer first and last year, person, event, tag, language, "with conversation" and "with material". Choices MUST come only from published talks. A filter that cannot distinguish anything SHALL be left out.

#### Scenario: Private data stays private
- **WHEN** a draft or a withdrawn talk has the tag "Geheim"
- **THEN** the tag is not among the choices

#### Scenario: All talks in one language
- **WHEN** every published talk is in German
- **THEN** there is no language filter

#### Scenario: Year of a talk
- **WHEN** a visitor chooses the years 2007 to 2009
- **THEN** talks dated 2007, March 2008 and 25 March 2009 appear, and talks without a date count by their labelled upload date

#### Scenario: Unknown value in the address
- **WHEN** the address holds a value that is not among the choices
- **THEN** the overview ignores it and answers normally

### Requirement: Immediate effect
Every change of a filter or of the search word on the overview SHALL update the talks below without reloading the page. All filters and the search word MUST apply together. The number of results MUST be announced to screen readers.

#### Scenario: Combine search and filter
- **WHEN** a visitor searches for "Goobi" and chooses the year 2009
- **THEN** only slides from talks of 2009 that contain "Goobi" appear

#### Scenario: Nothing matches
- **WHEN** no talk matches the filters
- **THEN** the page says so and offers to reset the filters

#### Scenario: Fast changes
- **WHEN** a visitor changes several filters quickly
- **THEN** the result of the last change stays

### Requirement: Shareable and robust
The address SHALL always describe the visible result. The filters MUST also work without JavaScript through an ordinary button.

#### Scenario: Share a result
- **WHEN** a visitor copies the address of a filtered overview and someone else opens it
- **THEN** they see the same filters and results

#### Scenario: Without JavaScript
- **WHEN** a visitor without JavaScript chooses filters and presses "Anwenden"
- **THEN** the filtered overview is loaded
