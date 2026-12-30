# Spec Delta

## Purpose

Let posts about a talk be found beyond the replies to its announcement.

## ADDED Requirements

### Requirement: Hashtag of a talk
The owner SHALL be able to set one optional hashtag that Mastodon accepts, helped by up to three suggestions from the title. No hashtag MUST be set without the owner's action.

#### Scenario: Refused
- **WHEN** Lea enters "re:publica"
- **THEN** nothing is saved and the rule is explained

### Requirement: Hashtags in the announcement and overview
The prefilled announcement SHALL end with the hashtags of talk and event, editable by the owner. Event groups of the overview SHALL show the event hashtag.

#### Scenario: Both hashtags
- **WHEN** talk and event have a hashtag
- **THEN** the prefilled text names both once

### Requirement: Posts under the talk hashtag
Below the conversation the system SHALL show public posts under the talk hashtag that are not part of the reply tree, oldest first, without storing them. It MUST leave out posts from before the time window and accounts that ask not to be indexed, as far as the asked server says so.

#### Scenario: Post outside the thread
- **WHEN** Sam writes a public post with the hashtag, not as a reply
- **THEN** it appears under "Auch unter #…" with a link to the original

#### Scenario: Quiet post
- **WHEN** a post is unlisted or private
- **THEN** it does not appear

### Requirement: Hiding
The owner of the talk and admins SHALL be able to hide a post or an account from this section and to show it again. Others MUST NOT.

#### Scenario: Unwanted post
- **WHEN** Lea hides a post
- **THEN** no visitor sees it under this talk, and under "Verwalten" she can bring it back

### Requirement: Wall for hashtags
A click on the hashtag of a talk or an event SHALL open the configured wall of posts with a search for it, by default the Mastowall on mastodon.social. Without a configured wall it SHALL open the hashtag page of a Mastodon server.

#### Scenario: Default
- **WHEN** a visitor clicks "#40C3"
- **THEN** the Mastowall opens on mastodon.social and shows posts with #40C3
