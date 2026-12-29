## ADDED Requirements

### Requirement: Role is granted on the server
An administrator SHALL be an existing account to which an operator granted the role by command. The app MUST NOT offer a way to obtain the role in the browser.

#### Scenario: Grant and revoke
- **WHEN** the operator grants or revokes the role for `name@domain`
- **THEN** it applies from that account's next request

#### Scenario: Unknown account
- **WHEN** the account has never signed in
- **THEN** the command fails and creates nothing

### Requirement: Administration area
The system SHALL offer administrators a list of all talks with title or draft state, author, event and state, searchable by title and author, from which a talk can be deleted.

#### Scenario: Not an administrator
- **WHEN** anybody else requests an address of the administration area
- **THEN** the answer is 404 and no link to the area is shown

#### Scenario: Other people's drafts
- **WHEN** an administrator sees a draft in the list
- **THEN** its slides and source file remain inaccessible
