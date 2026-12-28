# One conversation in the player and in the Fediverse

## Purpose

Participants use their usual account and find the public conversation again in both views.

## ADDED Requirements

### Requirement: Connect talk and selected slide

**MUST** – The speaker can connect a public main post with the talk and publish a selected slide as a direct image reply with alt text and permalink. Only with the main post are conversation and reactions offered in the player. Sharing a web link remains possible independently.

#### Scenario: Show slide 17

- **WHEN** Lea announces the talk and deliberately posts slide 17 as an image
- **THEN** Sam sees in the home service the main post and below it exactly the chosen slide. The backlink opens v1/17. The other slides are not posted.

### Requirement: Reply publicly in both directions

**MUST** – The player shows the public conversation tree of the origin server with indentation, direct predecessor, author, original and available comment reactions. A reply from the player goes through the chosen home account to the correct post. The slide relation is kept within the branch.

#### Scenario: Conversation across two servers

- **WHEN** Sam asks below the image, Lea replies in the player, Sam replies to Lea and Jo replies to Sam's first question
- **THEN** after refreshing, all four posts appear exactly once in the conversation. Lea and Jo are direct replies to Sam, Sam's follow-up sits under Lea. The originals confirm senders, parents and reactions.

#### Scenario: Slide without its own image post

- **WHEN** Sam submits a first question in the player on a slide not yet shared as an image
- **THEN** Sam replies to the main post with the visible permalink. The question and its replies stay assigned to this slide.

#### Scenario: Public boundary

- **WHEN** a private post occurs in the delivered data or the service does not provide the thread
- **THEN** no private content appears. If the thread is missing, the slide remains readable with a notice and a link to the original.

### Requirement: Reactions on comments and mentions

**MUST** – Likes and boosts of a comment are queried from that comment's server; values that cannot be determined stay hidden. Replies visibly prefill the mentions of the person replied to and of the speaker.

#### Scenario: Like on a remote comment

- **WHEN** Jo likes Sam's question on Jo's own server and that server reports the like only to Sam's server
- **THEN** the player shows on Sam's question the count from Sam's server.

### Requirement: Reactions on the talk

**MUST** – Likes and boosts in the player are addressed only to the main post. With a matching active permission, setting and undoing each require one click without external navigation and without a management account.

#### Scenario: A heart for the talk

- **WHEN** Sam sets a like in the player, pages on and later switches the version
- **THEN** it remains one like on the same talk. Reactions on images and comments do not change the talk's counts. A copied link or an opened dialog never counts as an action.
