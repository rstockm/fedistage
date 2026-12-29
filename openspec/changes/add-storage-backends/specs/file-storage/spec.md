# Spec Delta

## Purpose

Keep presentation files on the local disk or in an S3-compatible store, with the same protection and the same behavior for presenters and visitors.

## ADDED Requirements

### Requirement: Operator chooses the store
The operator SHALL choose between local storage and an S3-compatible store through settings. Local storage MUST be the default. The S3 endpoint MUST be freely selectable. The app MUST NOT start with incomplete or invalid settings.

#### Scenario: Update without new settings
- **WHEN** an existing installation is updated and no store is set
- **THEN** all existing slides, cards and drafts remain available without moving files

#### Scenario: Store of any provider
- **WHEN** the operator sets endpoint, region, bucket and credentials of an S3-compatible service
- **THEN** new originals, slide images, cards and thumbnails are stored there

#### Scenario: Missing setting
- **WHEN** `s3` is chosen and the bucket or a credential is missing
- **THEN** the start stops with a message that names the setting but shows no secret

### Requirement: Same protection in every store
Every retrieval SHALL pass the visibility check of the app. The app MUST NOT hand out addresses of the store. Document parsers MUST run without network access and without the credentials.

#### Scenario: Foreign draft
- **WHEN** another person requests an image of Lea's draft
- **THEN** the app refuses it, regardless of the store

#### Scenario: Withdrawn talk
- **WHEN** Lea withdraws a talk whose files are in the S3 store
- **THEN** its slide images, cards and thumbnails answer 410 from the next request on

### Requirement: Failures are visible and leave nothing half-finished
The app SHALL report a failure of the store clearly. It MUST NOT switch to another store by itself, and MUST NOT release a version whose files are incomplete.

#### Scenario: Upload cannot be saved
- **WHEN** the store refuses the file or the local disk is full
- **THEN** Lea receives a message and can try again, and no draft remains in processing

#### Scenario: Store fails during import
- **WHEN** the store becomes unreachable while slides are being processed
- **THEN** the import ends as failed with a message that names the storage and not the document as the cause

#### Scenario: Store fails while visitors read
- **WHEN** a visitor opens a published slide and the store is unreachable
- **THEN** the page with text and conversation still appears, and the image answers 503 without being cached

#### Scenario: Health check during an outage
- **WHEN** the S3 store is unreachable and database and local directory work
- **THEN** the health check stays at 200 and makes no request to the store

### Requirement: Check of the store
An operator command SHALL test writing, reading and deleting with the current settings and MUST remove its test file. For S3 it MUST fail if the test file can be read without credentials.

#### Scenario: Bucket is public
- **WHEN** the bucket allows anonymous reading
- **THEN** the command ends with an error status and explains the risk

#### Scenario: Wrong credentials
- **WHEN** the store refuses the credentials
- **THEN** the command ends with an error status and prints no secret

### Requirement: Move between the stores
An operator command SHALL copy the files of all versions from one store to the other and verify every copy. It MUST be repeatable and MUST NOT delete or change anything at the source.

#### Scenario: Continue after an interruption
- **WHEN** the command is interrupted and started again
- **THEN** it skips complete copies and copies the rest

#### Scenario: File missing at the source
- **WHEN** a file belonging to a version is missing at the source
- **THEN** the command copies the others, names the missing file and ends with an error status
