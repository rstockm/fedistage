## ADDED Requirements

### Requirement: Author and administrators delete a talk
The system SHALL let the author of a talk and every administrator delete it permanently, whether it is a draft, published or withdrawn. Nobody else MUST be able to.

#### Scenario: Author deletes a published talk
- **WHEN** the author confirms the deletion
- **THEN** all versions, slides, stored files, search entries and material offers of the talk are gone
- **THEN** the talk, slide and image addresses answer 404 and the talk appears in no list

#### Scenario: Somebody else tries
- **WHEN** a signed-out visitor or another account that is no administrator requests the deletion
- **THEN** nothing changes and no information about the talk is revealed

#### Scenario: No confirmation
- **WHEN** the deletion is sent without the confirmation, or requested with GET
- **THEN** nothing is deleted

#### Scenario: Import is still running
- **WHEN** a talk is deleted while its file is being processed
- **THEN** no files of the talk remain after the worker has stopped

### Requirement: Fediverse posts are named, not deleted
The confirmation SHALL state that posts in the Fediverse remain and MUST link the announcement and slide picture posts known for the talk.

#### Scenario: Announced talk
- **WHEN** the confirmation of an announced talk is shown
- **THEN** it links the announcement post

### Requirement: Deleted imports stay deleted
The archive import MUST NOT recreate a talk that was deleted or whose only draft was discarded.

#### Scenario: Import runs again
- **WHEN** an imported talk was deleted and the same archive is imported again
- **THEN** the talk is reported as deleted and not created

### Requirement: Authors reach withdrawn talks
"Meine Vorträge" SHALL list the author's withdrawn talks, marked as withdrawn, with deletion as their only action.

#### Scenario: Delete after withdrawal
- **WHEN** the author opens "Meine Vorträge" after withdrawing a talk
- **THEN** the talk is listed and can be deleted
