## MODIFIED Requirements

### Requirement: Reply publicly in both directions

The player MUST show the whole public conversation tree of the announcement on every slide, with indentation, direct predecessor, author, original and available comment reactions. It SHALL NOT filter or assign comments by slide. A new comment from the player MUST reply to the announcement without an added slide link; a reply MUST go to the chosen post.

#### Scenario: Deep link to a slide

- **WHEN** Sam opens the permalink of slide 17
- **THEN** the player shows the same conversation as on any other slide, without a scope switch.

#### Scenario: New comment on a slide page

- **WHEN** Sam submits a new comment on a slide page, whether or not that slide was posted as an image
- **THEN** it is a direct reply to the announcement and its text is what Sam wrote.

#### Scenario: Conversation across two servers

- **WHEN** Sam asks below a slide image, Lea replies in the player, Sam replies to Lea and Jo replies to Sam's first question
- **THEN** after refreshing, all four posts appear exactly once with their correct parents.

#### Scenario: Public boundary

- **WHEN** a private post occurs in the delivered data or the service does not provide the thread
- **THEN** no private content appears. If the thread is missing, the slide remains readable with a notice and a link to the original.
