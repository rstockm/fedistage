# ADR-0008: Common runtime with two documented ways of operation

- Status: Proposed
- Date: 2026-12-20
- Responsible: release and operations
- Affected guideline: GUIDELINES.md §§3.2, 5, 8, 9.4, 12; OPERATIONS-GUIDELINES.md §§5.2–8
- Supersedes: none
- Superseded by: none

## Context

[ADR-0001](0001-verteilung.md) requires a complete GitHub repo and free choice of server environment. The framework requirements for service apps describe only Cloudron by default. Web service, import and administration need the same safeguards outside it.

## Decision

The official source is a versioned GitHub source state with Python package, frontend sources, lockfiles, migrations and documented system requirements. The assets are built from the same sources on all target systems. There are no diverging feature packages, platform branches, built-in domains or mandatory queries to a central service.

The app knows only the [common contract](../betrieb.md): settings via environment variables and protected key files, HTTP/WSGI, import process, management commands, signals, health check and logs. An operator can map these interfaces to another process manager. Local development and tests need no Cloudron variables.

For the operational release after the MVP demonstration we document and test two ways:

1. **[Linux](../linux.md):** reference Debian 13, systemd for processes and timers, nginx for HTTPS, local service accounts and backup by the operator.
2. **[Cloudron](../cloudron.md):** our instance. CLI with server build from the same source state, platform proxy, supervisor, scheduler and backup via the platform.

Outside Cloudron, documented host paths, own backups and systemd replace the requirements on `/app/data`, addons and scheduler. Feature scope, minimum protection, tests and recovery objectives apply unchanged. The [local storage](0009-lokale-dateien.md) follows the same structure on both ways.

## Alternatives

A prescribed container format would pre-empt the operating decision. Separate application packages per platform make security updates harder. A universal installer would have to guess numerous local decisions on TLS, permissions and paths.

## Consequences

Additional effort for two operating manuals and a common test matrix. Platform adaptations belong only in start scripts, process definitions, build and operating documents. System packages may differ; relevant versions and render comparison are part of the release. Further installation ways are welcome as soon as the checks are traceable.

## Verification

A single tag goes through fresh installation, update from the predecessor, failure, backup and restore with two operators. Without a Cloudron environment and under freely chosen paths, the normal Linux installation must be able to run all features. The Cloudron installation must not require a locally built image.

## Supersession

If a feature requires additional system services or a target platform prevents the protective measures, a successor ADR is needed before changing the architecture or discontinuing a way of operation.
