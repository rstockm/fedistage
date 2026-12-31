## ADDED Requirements

### Requirement: Sign-in for uploading with any relevant service

The system SHALL let people sign in for uploading with a personal account of Mastodon, GoToSocial, Pixelfed, Friendica, Akkoma, Pleroma, PeerTube, Lemmy, Misskey, Sharkey or Loops. Other services MUST work if they offer WebFinger and a publicly readable profile. The system MUST choose the way itself and MUST NOT ask for a password.

#### Scenario: Pixelfed

- **WHEN** Jo enters a Pixelfed account and confirms at Pixelfed
- **THEN** Jo is signed in and can upload; only read permission was requested and FediStage keeps no token

#### Scenario: PeerTube

- **WHEN** Robin enters a PeerTube account
- **THEN** FediStage shows the profile code instead of an error

#### Scenario: Service unreachable

- **WHEN** the home service does not answer
- **THEN** FediStage says so and nobody is signed in

### Requirement: Proof by profile code

The system SHALL show a random code that is bound to the browser session and the entered account and expires after 30 minutes. It MUST sign in only if the code is in the description or a field of exactly this account's profile, read from its home service. A code MUST work only once, and the number of checks per code MUST be limited.

#### Scenario: Code found

- **WHEN** Robin saves the code in the profile description and chooses "Check"
- **THEN** Robin is signed in, returns to the task and is told that the code can be removed

#### Scenario: Code not found yet

- **WHEN** the profile does not contain the code
- **THEN** the page keeps the same code, explains that some services show changes late, and allows another check

#### Scenario: Another browser or an expired code

- **WHEN** a code from another session or an expired code is in the profile
- **THEN** nobody is signed in

#### Scenario: Shared account

- **WHEN** the entered address belongs to a group, such as a PeerTube channel or a Lemmy community
- **THEN** FediStage refuses and asks for the personal account

### Requirement: One account, one owner

The system SHALL treat the same Fediverse address as the same person, whichever way it was confirmed.

#### Scenario: Switching the way

- **WHEN** Lea has uploaded after signing in at the home service and later signs in by profile code
- **THEN** Lea sees and manages the same talks

### Requirement: Fallback after a failed confirmation

The system SHALL offer the profile code when confirmation at the home service fails or is cancelled during sign-in for uploading.

#### Scenario: Consent page reports an error

- **WHEN** the home service returns an error
- **THEN** nobody is signed in and the sign-in page offers the profile code for the same account

### Requirement: Honest limits after sign-in

The system SHALL state plainly when an account can upload but cannot announce or react from FediStage.

#### Scenario: Liking with a PeerTube account

- **WHEN** Robin, signed in by profile code, chooses "Like"
- **THEN** FediStage explains that this service does not allow it from here; Robin stays signed in and nothing is sent

### Requirement: Profile links of other services

The account field SHALL accept personal profile links as Pixelfed, PeerTube, Lemmy, Friendica and NodeBB show them, besides `@name@server`.

#### Scenario: PeerTube link

- **WHEN** Robin pastes `https://tube.example/a/robin/video-channels`
- **THEN** FediStage recognises `robin@tube.example`
