# ADR-0001: Shared GitHub repo and platform-independent operation

- Status: Accepted
- Date: 2026-12-20
- Responsible: maintainer (explicit requirement on GitHub, portability and own instance)
- Affected guideline: GUIDELINES.md §§3, 10, 12; OPERATIONS-GUIDELINES.md §§5–8; Framework-ADR-0002
- Supersedes: none
- Superseded by: none

## Context

At 40C3, people should be able to develop together and afterwards run the application in their own server environment. Anyone using a different process manager, reverse proxy or hosting provider needs the same checked source state for this.

## Decision

GitHub is the shared development repo and the complete source for installation and all updates. This also applies to our own instance. Application, packaging, migrations, reproducible build, tests, configuration template and instructions are versioned together. Each operator's own credentials, domains and user data stay with that operator.

Application packages, configuration, start commands and migrations are platform-neutral. Several ways of operation use the same version. Traceable instructions for experienced administrators are sufficient. There is no mandatory installer, no project-specific registry and no central update or login service.

Our own installation runs as a Cloudron Custom App. Here the Cloudron CLI transfers the source state directly and the server builds the package. This way requires no local Docker or Compose step. Cloudron-specific paths, addons and lifecycle rules stay in the packaging. GitHub receives no operator credentials.

## Alternatives

- A Cloudron-only package excludes other server environments.
- Separate application branches or private packaging repos can drift apart.
- A centrally triggered update of all installations would override other operators' maintenance windows and release decisions.

## Consequences

The framework's Cloudron requirements apply to our own instance. For further target systems we extend its restriction to Cloudron in OPERATIONS-GUIDELINES.md §5.2. Equivalent security, migration, backup and rollback checks apply everywhere. The [operating contract](../betrieb.md) and [ADR-0008](0008-betriebswege.md) spell out the proposed ways of operation.

## Verification

A second person sets up an instance on a different platform using the public instructions. The first instance stays unreachable during the test. They install a follow-up release and check data, links, configuration and rollback. Neither a private repository nor files from the first deployment or its platform services may be required.

## Supersession

Binding to a platform or changing the shared source requires a successor ADR with a tested migration path for existing operators.
