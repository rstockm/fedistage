## ADDED Requirements

### Requirement: Links of the reading texts

The player SHALL list the links found in the reading text of the current slide and, separately,
those of all slides of the version, in order of appearance and including repeats.

#### Scenario: Known site
- **WHEN** a link leads to a site with a symbol, such as YouTube
- **THEN** its symbol precedes it, otherwise a general one, and nothing is requested from that site

#### Scenario: Paging
- **WHEN** another slide is shown
- **THEN** "On this slide" names the links of that slide

#### Scenario: No links
- **WHEN** no slide of the version contains a link
- **THEN** the card is not shown

#### Scenario: Long address
- **WHEN** an address is wider than the column
- **THEN** it wraps within the card, preferably after a slash or before a parameter
