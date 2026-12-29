# Spec Delta

## Purpose

Say once what a conference is, for all talks given there.

## ADDED Requirements

### Requirement: Shared events
Talks naming the same event, apart from case and spaces, SHALL belong to one event with a public page listing its published talks. The page MUST NOT be public while no published talk belongs to it.

#### Scenario: Two spellings
- **WHEN** Lea enters "Chaos Camp" and Sam "chaos  camp"
- **THEN** both talks belong to one event

#### Scenario: Drafts only
- **WHEN** only a draft names an event
- **THEN** visitors do not find its page

### Requirement: Who may change an event
Only accounts with a published, not withdrawn talk at the event and admins SHALL change it. A change of the name MUST reach its talks and the search. Only admins SHALL join two events with published talks by giving one the name of the other; a name that no published talk uses can be taken by any editor, without taking over its data.

#### Scenario: No talk there
- **WHEN** someone without a published talk at the event tries to edit it
- **THEN** the request is rejected

#### Scenario: Name of another event
- **WHEN** a speaker renames an event to the name of another one
- **THEN** nothing is saved and the reason is shown

### Requirement: Lookup in Wikidata
The system SHALL contact Wikidata only when an editor searches or picks a result, MUST NOT store anything before saving, and SHALL keep working without Wikidata.

#### Scenario: Take over
- **WHEN** an editor picks a result
- **THEN** dates, place, website and hashtag appear in the form for checking, and the name stays

#### Scenario: Unreachable
- **WHEN** Wikidata does not answer
- **THEN** a message appears and all fields can be filled by hand
