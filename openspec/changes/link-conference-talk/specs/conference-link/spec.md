# Spec Delta

## Purpose

Lead visitors from the slides of a talk to its programme page and its recording, without loading anything from there.

## ADDED Requirements

### Requirement: Recognise the pasted address
The system SHALL recognise talk pages of pretalx, the Congress Hub and Fahrplan, media.ccc.de and PeerTube from the address the owner pastes, and SHALL show system, host, title and, where available, event and date for checking. It MUST NOT save anything before the owner confirms.

#### Scenario: Recording on PeerTube
- **WHEN** Lea pastes the address of her video on a PeerTube instance
- **THEN** she sees its title, the host and the day of publication, and visitors see nothing yet

#### Scenario: Programme page that redirects
- **WHEN** the pasted pretalx address redirects to the Fahrplan of the Congress
- **THEN** the talk is recognised there and the address of the Fahrplan page is offered

#### Scenario: Unknown page
- **WHEN** Lea pastes the address of a page that belongs to none of the supported systems
- **THEN** she is told which systems are supported and that other links fit under "Material", nothing is saved and the address stays in the field

#### Scenario: Server does not answer
- **WHEN** the server of the address cannot be reached or gives no usable data
- **THEN** Lea gets a message naming the host, and existing links stay unchanged

### Requirement: One programme page and one recording
A talk SHALL have at most one programme page and at most one recording. A confirmed new address SHALL replace the previous one of the same kind, and the confirmation MUST name the link that will be replaced.

#### Scenario: Programme page and recording
- **WHEN** Lea links a pretalx page and later a PeerTube video
- **THEN** the talk page shows both

#### Scenario: Recording on a second platform
- **WHEN** the talk is linked to a recording on PeerTube and Lea pastes the same talk on media.ccc.de
- **THEN** the confirmation names the PeerTube link, and after confirming only media.ccc.de is shown

#### Scenario: Talk given again
- **WHEN** Lea gives the talk at a second conference and uploads those slides as a presentation of its own
- **THEN** each presentation has its own programme page and recording

### Requirement: Links on the talk page
The talk page SHALL show the confirmed links in every published version, each with its kind, the host it leads to and the stored title and, where available, event and date. The links MUST work without JavaScript, and showing them MUST NOT load anything from other servers.

#### Scenario: Open the recording
- **WHEN** Robin follows "Aufzeichnung · fair.tube"
- **THEN** the page of the video opens on fair.tube

#### Scenario: Target page has vanished
- **WHEN** the programme page no longer exists
- **THEN** FediStage still shows the stored title, event and date of the talk there

#### Scenario: Markup in the title
- **WHEN** the title of the linked page contains HTML
- **THEN** it is shown as plain text

#### Scenario: Nothing linked
- **WHEN** a talk has neither link
- **THEN** its page looks as before

### Requirement: Owner decides
Only the owner SHALL be able to look up, confirm, replace and remove links. Linking MUST NOT change the event, date or description the owner entered.

#### Scenario: Remove a link
- **WHEN** Lea removes the recording
- **THEN** visitors no longer see it, and the programme page stays

#### Scenario: Not the owner
- **WHEN** someone else tries to look up or save a link for the talk
- **THEN** the request is rejected, no other server is contacted and nothing changes

#### Scenario: Altered confirmation
- **WHEN** the confirmed data was altered, belongs to another talk or is older than an hour
- **THEN** nothing is saved and Lea is asked to paste the address again

#### Scenario: Talk withdrawn
- **WHEN** Lea withdraws the talk
- **THEN** its links are no longer accessible

### Requirement: Limited access to other servers
The system SHALL contact only public https addresses, and only the server of the pasted address, its redirects and the data servers set by the admin. It SHALL limit redirects, size and time.

#### Scenario: Internal address
- **WHEN** the pasted address or a redirect leads to an address that is not public
- **THEN** it is not contacted and Lea gets a message

#### Scenario: Foreign host in the page
- **WHEN** a page claims to be pretalx but names an API on another host
- **THEN** that host is not contacted and nothing is saved

#### Scenario: Oversized answer
- **WHEN** an answer exceeds the size or time limit
- **THEN** the request stops with a message
