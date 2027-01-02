## ADDED Requirements

### Requirement: Open the recording at a slide

The system SHALL show, on each slide with released times, a link to that spot in the recording. The link MUST work without JavaScript, and showing it MUST NOT load anything from other servers.

#### Scenario: Watch a slide

- **WHEN** Robin opens slide 18, for which Lea released 12:43, and follows "Ansehen ab 12:43"
- **THEN** the page of the recording opens at 12:43

#### Scenario: Slide shown twice

- **WHEN** Lea returned to slide 10 later in the talk and released both times
- **THEN** slide 10 offers both times

#### Scenario: Slide not shown

- **WHEN** a slide has no time
- **THEN** it shows no such link and otherwise looks as before

### Requirement: Suggest times

The system SHALL suggest times to the owner from the existing preview pictures of a linked recording on PeerTube or media.ccc.de. It SHALL mark places it cannot decide reliably. It MUST NOT publish a suggestion by itself.

#### Scenario: Suggestion ready

- **WHEN** Lea requests a suggestion for a recording that mostly shows her slides full screen
- **THEN** she sees a suggested time for each recognised slide, and visitors see nothing yet

#### Scenario: Drawing or animation

- **WHEN** the recording shows a slide with a drawing on it or only half built up
- **THEN** it is still assigned to this slide

#### Scenario: Change of slide during a camera shot

- **WHEN** the recording shows slide 14, then the camera, then slide 10
- **THEN** slide 10 starts where it becomes visible and is marked as uncertain

#### Scenario: Slides do not fit

- **WHEN** the recording hardly ever shows slides of this version
- **THEN** no times are suggested and Lea is told why

#### Scenario: Slides only in part of the picture

- **WHEN** the recording shows the slides as picture-in-picture or on the filmed screen and Lea marks this area
- **THEN** slides shown there are recognised too

#### Scenario: Pictures far apart

- **WHEN** the PeerTube recording has a preview picture only every 30 seconds
- **THEN** each suggested time is at or before the first picture of the slide, the possible range is shown, and slides not found are listed

#### Scenario: No preview pictures

- **WHEN** the recording has no preview pictures or its server does not answer
- **THEN** Lea gets a clear message and can enter times by hand

### Requirement: Times as a list

The system SHALL accept times as a text list with one line per change of slide, for recordings on media.ccc.de and PeerTube alike. It MUST NOT release a pasted list by itself.

#### Scenario: Paste a list

- **WHEN** Lea pastes `12:43 18` and `31:20 18` for her PeerTube recording and releases the times
- **THEN** slide 18 offers both times and the links open the PeerTube page there

#### Scenario: Faulty line

- **WHEN** a line has no valid time or names a slide that this version does not have
- **THEN** the line is named in the message, nothing is saved and her text is kept

### Requirement: Owner decides

The system SHALL let only the owner request, enter, correct, release and remove times. Times SHALL apply to exactly one version.

#### Scenario: Correct and release

- **WHEN** Lea changes the time of slide 7 and releases the times
- **THEN** visitors see the corrected time

#### Scenario: Invalid time

- **WHEN** Lea enters a time beyond the end of the recording
- **THEN** it is rejected and her other entries are kept

#### Scenario: Not the owner

- **WHEN** someone else tries to request or change times
- **THEN** the request is rejected and nothing changes

#### Scenario: New version

- **WHEN** Lea publishes a new version
- **THEN** it starts without times, and the old version keeps its own

#### Scenario: Talk withdrawn

- **WHEN** Lea withdraws the talk
- **THEN** its times are no longer accessible

### Requirement: Limited access to other servers

The system SHALL contact, for a suggestion, only the server of the linked PeerTube recording or the voctoweb servers set by the admin, and SHALL limit amount and duration. Slides and drafts MUST NOT be sent there.

#### Scenario: Foreign address in the answer

- **WHEN** an answer refers to another server, or the recording to an address that is not public
- **THEN** that server is not contacted and the suggestion fails with a message

#### Scenario: Oversized pictures

- **WHEN** a picture or the total amount exceeds the limits
- **THEN** the job stops, temporary files are deleted and waiting imports continue
