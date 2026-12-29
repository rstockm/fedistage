# 0015: Administrators and permanent deletion

- Status: accepted
- Date: 2026-12-29
- Deciders: Ralf Stockmann

## Context and problem

Operators must be able to remove talks and maintain events. Sign-in is only through a Fediverse account (ADR 0003); there are no passwords. Published talks could only be withdrawn (ADR 0005).

## Options

- Role flag on the account, granted by a command on the server: nothing new to secure; needs server access.
- List of accounts in an environment variable: visible in the configuration; changes need a restart.
- Django admin with passwords: ready made, but a second sign-in path and forms that bypass files and search index.

## Decision

`is_staff`, granted by command, with own pages. Authors and administrators may delete a talk permanently, without recycle bin. Withdrawal stays. Posts in the Fediverse are not touched.

## Consequences

- Positive: no passwords, revocation is immediate, removal requests can be met.
- Negative: an administrator's home account is a high-value target; deletion can only be undone from a backup, and backups keep deleted data until they expire.

## Verification

Permission tests for author, administrator and others; test that no rows or files remain.

## Links

Change `talk-deletion`. ADR 0003, ADR 0005.
