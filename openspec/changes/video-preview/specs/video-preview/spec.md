## ADDED Requirements

### Requirement: Preview videos of a whole talk

An accepted material link for the whole talk that leads to a video SHALL be shown with preview picture and title
in the material card, and that card SHALL then come first beside the conversation. Reading the page MUST NOT load
anything from the video platform.

#### Scenario: PeerTube recording

- **WHEN** the speaker links a PeerTube video to the whole talk and the worker has asked the platform
- **THEN** every slide of the talk shows the material card on top with the preview

#### Scenario: Slide links and unreachable platforms

- **WHEN** a link belongs to a single slide, or the platform does not answer
- **THEN** it stays an ordinary link in its usual place

### Requirement: Start on the page or on the platform

The platform's player SHALL only be loaded when the preview is activated, and a link to the platform SHALL be
offered beside it. Without script the preview is a link to the platform.

#### Scenario: Paging while playing

- **WHEN** a video is playing and the reader pages to another slide
- **THEN** the video keeps playing
