# Local import and private preview

## Purpose

Before publishing, Lea can see which content others will read.

## ADDED Requirements

### Requirement: One private path for three formats

**MUST** – The app stores the file protected in its own local storage. It processes PDF, PPTX and ODP in isolation, without network access and with size and time limits. Only the owner may open the preview with slides and correctable reading text.

#### Scenario: From original to preview

- **WHEN** Lea transfers the example talk in one of the three formats and opens it again after the save confirmation
- **THEN** Lea can check all 20 slides in order under “My talks” and add the image description. Office notes and hidden Office slides stay private.

#### Scenario: Processing not possible

- **WHEN** the file is unreadable or the required process isolation is missing
- **THEN** the import is safely rejected or terminated. Lea receives a notice and no public page or image card is created.
