## ADDED Requirements

### Requirement: Preview before posting a slide

The system SHALL show the speaker image, text, image description, account and target of a slide
post and MUST NOT send it before the speaker confirms on that page.

#### Scenario: Open the preview
- **WHEN** the speaker chooses to post a slide for discussion
- **THEN** the preview is shown and nothing is sent

#### Scenario: Right still missing
- **WHEN** the speaker confirms without the right to post images
- **THEN** consent is asked and the preview returns, nothing sent yet

#### Scenario: Not at the stage
- **WHEN** the speaker opens the sharing panel of the player
- **THEN** it offers no posting
