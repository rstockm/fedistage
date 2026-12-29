# Spec Delta

## Purpose

Lead visitors from the slides of a talk to its programme page and its recording, without loading anything from there.

## ADDED Requirements

### Requirement: Recognise the pasted address
The system SHALL recognise talk pages of pretalx, the Congress Hub and Fahrplan, media.ccc.de and PeerTube from the address the owner pastes, and SHALL show system, host, title and, where available, event and date for checking. It MUST NOT show a link to visitors before the owner has seen the result and then published the talk or, for a published talk, confirmed the link.

#### Scenario: Recording on PeerTube
- **WHEN** Lea pastes the address of her video on a PeerTube instance for her published talk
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

### Requirement: Link with the upload
The form for uploading a new talk SHALL offer an optional field for the address of the programme page or recording. The private preview SHALL show the result and let the owner add, replace and remove links before publishing. A failed lookup MUST NOT affect the upload.

#### Scenario: Upload with programme page
- **WHEN** Lea chooses her file, pastes the address of her pretalx page and submits the form
- **THEN** the private preview shows title, event and date from there, and after publishing the talk page shows the link

#### Scenario: Without an address
- **WHEN** Lea leaves the field empty
- **THEN** the upload works as before and no other server is contacted

#### Scenario: Lookup fails during the upload
- **WHEN** the address is not recognised or its server does not answer
- **THEN** the slides are uploaded and processed anyway, the preview gives the reason and keeps the address, and Lea can publish without it

#### Scenario: New address when publishing
- **WHEN** Lea enters another address in the preview and publishes at once
- **THEN** the preview shows the result first and the talk is not published until she publishes again

#### Scenario: New version
- **WHEN** Lea uploads a new version of an existing talk
- **THEN** the form has no such field and the links of the talk stay

### Requirement: One programme page and one recording
A talk SHALL have at most one programme page and at most one recording. A new address SHALL replace the previous one of the same kind. For a published talk, the confirmation MUST name the link that will be replaced.

#### Scenario: Programme page and recording
- **WHEN** Lea links a pretalx page and later a PeerTube video
- **THEN** the talk page shows both

#### Scenario: Recording on a second platform
- **WHEN** the published talk is linked to a recording on PeerTube and Lea pastes the same talk on media.ccc.de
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
