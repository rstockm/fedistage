# A link as a material suggestion

## Purpose

The audience can have recordings and photos linked with the speaker's consent.

## ADDED Requirements

### Requirement: Suggest privately and link deliberately

**MUST** – A confirmed identity can privately suggest a public HTTPS link on the talk or on the current slide. Only sender and speaker see the request. Only an accepted link appears publicly. Both sides can remove it. The media stay on their origin service.

#### Scenario: PeerTube from 12:43

- **WHEN** Robin pastes the timestamped link on v1/17 and Lea accepts it
- **THEN** the reference opens the recording at the desired point. The link stays with v1/17 and the player loads no external media while reading.

#### Scenario: Offer Pixelfed

- **WHEN** Jo suggests a public Pixelfed post
- **THEN** Lea can accept or decline the link. After declining or later taking it back, no reference is public. The original remains unchanged.
