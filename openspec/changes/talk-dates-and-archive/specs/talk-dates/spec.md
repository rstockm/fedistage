# Spec Delta

## Purpose

Tell visitors when and where a talk was given, as precisely as it is known, and order talks by that time.

## ADDED Requirements

### Requirement: Date in the known precision
The owner SHALL be able to give a talk a date as year, as month and year, or as full date. The date MUST be optional. FediStage MUST NOT add a month or day that was not entered.

#### Scenario: Only the year is known
- **WHEN** the owner enters only the year 2007
- **THEN** the talk shows "2007" and no month or day

#### Scenario: Month and year are known
- **WHEN** the owner enters October 2007
- **THEN** the talk shows "Oktober 2007"

#### Scenario: Incomplete or impossible date
- **WHEN** the owner enters a day without a month, a month without a year, or 31 February
- **THEN** an error message names the problem, the entered values stay in the form and the stored date does not change

#### Scenario: Date out of range
- **WHEN** the owner enters a year before 1900 or a date more than one year ahead
- **THEN** the date is rejected, so that nobody can pin a talk to the top permanently

### Requirement: Date and event belong to the talk
Date and event SHALL apply to all versions of a talk. Only the owner MUST be able to change them, before and after publication. A change MUST NOT alter addresses, version numbers or slides.

#### Scenario: Correct a date later
- **WHEN** the owner corrects the date of a published talk under "Verwalten"
- **THEN** every version shows the new date and all slide links stay valid

#### Scenario: Private draft of a new version
- **WHEN** a published talk has a private draft of a new version
- **THEN** the draft page offers no fields for date and event, because a change would be public at once

#### Scenario: Foreign account
- **WHEN** another account sends a change for the talk
- **THEN** the answer is 404 and nothing changes

### Requirement: Honest display
Gallery card and talk page SHALL show the date of the talk. If it is unknown, they SHALL show the original upload date, otherwise the publication date in FediStage. Both substitutes MUST be labelled as upload.

#### Scenario: Date unknown for an imported talk
- **WHEN** an imported talk has no date and was uploaded to its origin on 21 March 2012
- **THEN** it shows "hochgeladen am 21. März 2012"

### Requirement: Order by time
Overview and profile SHALL order talks by the displayed date, newest first. Within a year, a talk with only a year MUST follow those with a month, and within a month, a talk without a day MUST follow those with a day.

#### Scenario: Old talk published today
- **WHEN** a talk dated 2007 is published today
- **THEN** it stands below a talk dated June 2025

#### Scenario: Mixed precision
- **WHEN** talks are dated 2009, March 2009, 25 March 2009 and November 2008
- **THEN** the order is 25 March 2009, March 2009, 2009, November 2008

#### Scenario: Talk without a date
- **WHEN** a talk without date and origin is published today
- **THEN** it is ordered by its publication, as before
