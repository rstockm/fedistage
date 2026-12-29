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
- **WHEN** the local disk is full or the web process is killed during an upload
- **THEN** no draft is left behind, and Lea can try again; if the process is still running, she receives a message

#### Scenario: Short outage during import
- **WHEN** the store refuses a few requests and then works again
- **THEN** the import continues and ends as usual

#### Scenario: Store fails during import
- **WHEN** the store stays unreachable while slides are being processed
- **THEN** the import ends as failed with a message that names the storage and not the document as the cause
- **AND** the worker continues with other imports and does not repeat this one by itself

#### Scenario: Store fails while visitors read
- **WHEN** a visitor opens a published slide and the store is unreachable
- **THEN** the page with text and conversation still appears, and the image answers 503 without being cached

#### Scenario: Store hangs
- **WHEN** the store accepts connections but does not answer, and a visitor unrolls many thumbnails
- **THEN** text pages and health check keep answering, and further images are refused at once for a while

#### Scenario: Outage while posting a slide
- **WHEN** Lea posts a slide as an image and the store is unreachable
- **THEN** Lea receives a message and nothing is posted

#### Scenario: Health check during an outage
- **WHEN** the S3 store is unreachable and database and local directory work
- **THEN** the health check stays at 200 and makes no request to the store

### Requirement: Check of the store
An operator command SHALL test writing, reading and deleting with the current settings and MUST remove its test file. For S3 it MUST fail if the test file can be read without credentials.

#### Scenario: Bucket is public
- **WHEN** the bucket allows anonymous reading
- **THEN** the command ends with an error status and explains the risk

#### Scenario: Privacy cannot be determined
- **WHEN** the request without credentials is neither answered nor refused, for example because of an outage
- **THEN** the command ends with an error status and does not report the bucket as private

#### Scenario: Wrong credentials
- **WHEN** the store refuses the credentials
- **THEN** the command ends with an error status and prints no secret

### Requirement: Move between the stores
An operator command SHALL copy the files of all versions from one store to the other and verify every copy. It MUST be repeatable and MUST NOT delete or change anything at the source.

#### Scenario: Continue after an interruption
- **WHEN** the command is interrupted and started again
- **THEN** it skips identical copies and copies the rest

#### Scenario: Damaged copy
- **WHEN** a file at the target has the same size but different content
- **THEN** the command replaces it and does not report it as complete before the contents match

#### Scenario: File missing at the source
- **WHEN** an original, slide image or card of a finished version is missing at the source
- **THEN** the command copies the others, names the missing file and ends with an error status
