# talk-license Specification

## Purpose

Every talk says under which license its slides may be reused: the presenter chooses it before publication, can change it at any time, and readers and co-speakers see it.

## Requirements

### Requirement: License before publication
The presenter SHALL choose the license of the slides in the draft, from CC0 1.0, the six Creative Commons 4.0 licenses and the Free Art License 1.3. Publishing from the draft MUST be refused if the form sends no offered license. A preset MUST NOT be stored before the presenter saves or publishes it. The confirmation before publishing SHALL name the license; without script it SHALL refer to the list.

#### Scenario: Chosen and published
- **WHEN** the presenter chooses CC BY-NC 4.0 in the draft, confirms and publishes
- **THEN** the published version has the license CC BY-NC 4.0

#### Scenario: Draft without a license
- **WHEN** a draft is published by a form that sends no license
- **THEN** it stays private and the presenter is asked to choose a license

#### Scenario: Unknown value
- **WHEN** a form sends a license that is not offered
- **THEN** the stored license stays as it was

### Requirement: Preset from the last upload
The first upload of an account SHALL preset CC BY-SA 4.0, every further one the license of the newest upload of this account. A new version of a talk SHALL preset the license of that talk.

#### Scenario: Second upload
- **WHEN** the newest upload of an account has the license CC BY 4.0 and the presenter uploads another talk
- **THEN** its draft presets CC BY 4.0 and says that it is the same as last time

#### Scenario: Other accounts
- **WHEN** somebody else uploads for the first time
- **THEN** their draft presets CC BY-SA 4.0

### Requirement: Changing the license later
The presenter SHALL be able to change the license of the current version under "Manage" at any time without a new version. Older versions MUST keep their license. The form SHALL say that people who already have the slides may go on using them under the previous license.

#### Scenario: Changed after publication
- **WHEN** the presenter changes the license from CC BY 4.0 to CC BY-SA 4.0 under "Manage"
- **THEN** the player shows CC BY-SA 4.0 for the current version, and older versions show what they showed before

#### Scenario: Old tab
- **WHEN** the license was changed in another tab and the presenter saves only a new title in an old one
- **THEN** the title changes and the newer license stays

#### Scenario: Talk without a license
- **WHEN** the presenter of a talk from before this change corrects its title without touching the license
- **THEN** the talk still has no license

#### Scenario: Foreign user
- **WHEN** a user who does not own the talk submits a license for it
- **THEN** the request is refused and nothing changes

### Requirement: License in the player
The player SHALL show the license of the opened version with its name and a link marked `rel="license"` to its text, also without script. Without a license it SHALL say that none is given. The facts below the title SHALL also carry the name as a small `rel="license"` link; without a license they carry nothing.

#### Scenario: Reading the license
- **WHEN** a visitor opens a version with the license CC BY-SA 4.0
- **THEN** they see "CC BY-SA 4.0" as a link to the license, with its elements

#### Scenario: No license
- **WHEN** a visitor opens a version without a license
- **THEN** the player says "Keine Lizenz angegeben"

### Requirement: License on the invitation of a co-speaker
The personal link of a co-speaker SHALL show the license of the published version or, before the first publication, of the previewed draft, and SHALL say that the owner can change it later. Without a license it SHALL say so. The license of a draft correction MUST NOT be shown. A later change of the license MUST NOT reset an answer.

#### Scenario: Before agreeing
- **WHEN** Kim opens the personal link of a draft with the license CC BY-SA 4.0
- **THEN** the page shows "CC BY-SA 4.0" as a link to the license above the answers

#### Scenario: Changed after agreeing
- **WHEN** Kim agreed and the owner changes the license under "Manage"
- **THEN** Kim still counts as agreed, and the personal link shows the new license

#### Scenario: Declined before publication
- **WHEN** Kim declined and the talk is not published
- **THEN** the page shows no license

### Requirement: Picker that shows the elements
With script, the picker SHALL show one switch per element (BY, NC, SA, ND) around a slide that carries the name of the resulting license. Every switch MUST be usable by mouse, touch and keyboard. Switching on NC, SA or ND SHALL switch on BY; SA and ND SHALL switch each other off; switching off BY SHALL switch off all others. Each such automatic change SHALL be explained. Without script, a plain list with the same choices SHALL remain.

#### Scenario: Excluding elements
- **WHEN** CC BY-SA 4.0 is selected and the presenter switches on ND
- **THEN** SA goes off, the slide shows CC BY-ND 4.0 and a note explains why

#### Scenario: Phone
- **WHEN** the picker is at most 640 px wide
- **THEN** the switches sit in the corners of the slide, and tapping a quarter of the slide switches its element

#### Scenario: Reduced motion
- **WHEN** the system asks for reduced motion
- **THEN** the name changes without animation
