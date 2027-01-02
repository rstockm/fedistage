## ADDED Requirements

### Requirement: Accounts come first

Pages SHALL show every speaker with a linked Fediverse account by that account, owner and co-speakers
alike. People without an account SHALL appear by name as plain text.

#### Scenario: Linked co-speaker
- **WHEN** Sam linked an account to the talk of Lea
- **THEN** card and talk page show the accounts of both

### Requirement: Account panel

Pointing at an account SHALL show its display name, a link to the account in the Fediverse and a link
to all talks of this person. A click or tap MUST open the same panel instead of leaving the page.

#### Scenario: Phone
- **WHEN** a visitor taps an account on a phone
- **THEN** a sheet opens at the edge, and a tap beside it only closes the sheet

#### Scenario: Keyboard
- **WHEN** the panel is opened with Enter and closed with Escape
- **THEN** the focus goes to its first link and back to the account

#### Scenario: Without script
- **WHEN** scripts do not run
- **THEN** the account leads to the profile, which shows display name and Fediverse address

#### Scenario: Unknown display name
- **WHEN** no display name is known
- **THEN** the panel shows the account only

### Requirement: Names in group headings

Grouped by person, each heading SHALL show the account followed by the display name, if known.

#### Scenario: Group of a person
- **WHEN** a visitor groups the overview by person
- **THEN** the heading reads "@sam@other.example" with "Sam" beside it
