## ADDED Requirements

### Requirement: Find parts of words
Search SHALL match each search word at the beginning, in the middle and at the end of words in published slides, without wildcards and regardless of case and diacritics. A slide MUST match all search words.

#### Scenario: End of a compound
- **WHEN** Sam searches for “licht”
- **THEN** slides with “Polarlicht” and “Nordlichter” are found

#### Scenario: Short word
- **WHEN** Sam searches for “KI”
- **THEN** slides with “KI” and “GenKI” are found

#### Scenario: Several words
- **WHEN** Sam searches for “licht eis” and no slide contains both
- **THEN** there is no hit

#### Scenario: Very many matching words
- **WHEN** a search word is part of more words than the limit allows
- **THEN** search still answers and all words beginning with it are considered
- **AND** some hits inside longer words may be missing

#### Scenario: Withdrawn talk
- **WHEN** the talk is withdrawn
- **THEN** parts of its words no longer lead to it
