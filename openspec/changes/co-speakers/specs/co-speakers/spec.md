# Spec Delta

## Purpose

Name everyone who gives a talk, only with their consent and without requiring a Fediverse account.

## ADDED Requirements

### Requirement: Naming co-speakers
Only the owner of a talk SHALL add and remove co-speakers, by name, before and after publication. The system SHALL show the owner one personal link per person and MUST NOT send it itself. Removing a person MUST make the link invalid.

#### Scenario: Two co-speakers
- **WHEN** Lea adds "Sam" and "Kim" to her draft
- **THEN** both are listed as open, each with an own link to copy

#### Scenario: Someone else
- **WHEN** another account, including a linked co-speaker, tries to change the list
- **THEN** the request is rejected

#### Scenario: Removed person
- **WHEN** Lea removes Kim and Kim opens the link
- **THEN** the page is not found

### Requirement: Answer through the personal link
The link SHALL show the title, the owner and, until the talk is published, a private preview of the slides. The person SHALL be able to agree with a linked account, agree with the name only, or decline, without an account for the last two. Opening the link MUST NOT change anything. The page MUST NOT be indexed or cached. A person who declined MUST NOT see the preview any more.

#### Scenario: Without an account
- **WHEN** Kim agrees with the name only
- **THEN** Kim counts as agreed and will appear as plain text

#### Scenario: Preview by a messenger
- **WHEN** a messenger fetches the link to show a preview
- **THEN** the answer stays open, and the messenger gets no title or slide picture as preview data

#### Scenario: Withdrawn talk
- **WHEN** the talk is withdrawn
- **THEN** the link answers `410`

### Requirement: Consequences of an answer
The page SHALL say beside each answer what follows from it, in particular that a refusal keeps the talk unpublished, or after publication only removes the name. After signing in, it SHALL say that the answer is still missing.

#### Scenario: Consequence of a refusal
- **WHEN** Kim opens the link before publication
- **THEN** the page says that the talk stays unpublished until Lea removes Kim or Kim agrees

### Requirement: Linking an account
An account SHALL only be linked after its control was proven in the same browser by one of the existing ways to sign in, with no permission beyond the profile. The person MUST see which account will be linked before confirming. The same account MUST NOT appear twice in one talk, and the owner's account MUST NOT be linked as co-speaker. Once an account is linked, only that account SHALL change the answer through the link.

#### Scenario: Sam links the account
- **WHEN** Sam signs in from the link and confirms the shown account
- **THEN** the account is linked and Lea sees it in her list

#### Scenario: Link passed on
- **WHEN** someone opens Sam's link after Sam linked an account, without being signed in as Sam
- **THEN** the answer cannot be changed

#### Scenario: Account added later
- **WHEN** Kim agreed with the name only and later links an account through the same link
- **THEN** the name leads to the profile from then on

### Requirement: Consent before publishing
The system MUST NOT publish a version while a co-speaker is open or has declined. The owner SHALL be able to confirm for an open person that they agreed, and the list MUST show this differently from an own answer. The owner MUST NOT confirm for a person who declined. An agreement SHALL apply to the talk including later versions.

#### Scenario: Somebody is open
- **WHEN** Lea publishes while Kim is open
- **THEN** nothing is published and the page names Kim

#### Scenario: Agreed in person
- **WHEN** Lea confirms that Kim agreed towards her and publishes
- **THEN** the talk is public with Kim's name

#### Scenario: Declined
- **WHEN** Sam declined and Lea tries to confirm for Sam or to publish
- **THEN** both are refused until Lea removes Sam from the list or Sam agrees through the link

#### Scenario: Added after publication
- **WHEN** Lea adds a person to a published talk
- **THEN** the talk stays public, and the name appears only after the agreement

### Requirement: Public naming
Card and talk page SHALL name the owner first and then everyone who agreed, in the order they were added. Names without an account are plain text. The search SHALL find the names of the co-speakers. A linked account SHALL get the talk in its public profile, in the person filter and in the person groups. The names of open and declined persons MUST NOT be public anywhere.

#### Scenario: Profile of a co-speaker
- **WHEN** a visitor opens the profile of Sam, who has uploaded nothing
- **THEN** the talk with Lea is listed there

#### Scenario: Name in the search
- **WHEN** a visitor searches for "Kim"
- **THEN** the talk is found

### Requirement: Announcement with co-speakers
The prefilled announcement SHALL mention linked accounts and name the others. The owner SHALL be able to edit the text before sending. Nothing is sent from the accounts of co-speakers.

#### Scenario: Prefilled text
- **WHEN** Lea opens the announcement of the talk with Sam and Kim
- **THEN** the text contains Sam's account as a mention and Kim's name

### Requirement: Removing the own name
Co-speakers SHALL be able to remove their name through their link after publication. It MUST disappear from pages, profile, filter, groups and search at once, and the owner SHALL see it under "My talks". The talk stays public; only the owner and administrators can withdraw or delete it, according to their existing rights. The page MUST say that posts already sent in the Fediverse stay.

#### Scenario: Sam changes their mind
- **WHEN** Sam removes the own name from the published talk
- **THEN** the talk stays public without Sam, and Lea sees a notice

#### Scenario: Next version
- **WHEN** Lea wants to publish a new version afterwards
- **THEN** she first has to remove Sam from the list, or Sam agrees again
