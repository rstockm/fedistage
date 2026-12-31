# Design

Architecture decision: [ADR-0021](../../../docs/adr/0021-co-speakers.md). Sign-in: [ADR-0003](../../../docs/adr/0003-fediverse-anmeldung.md), [ADR-0020](../../../docs/adr/0020-profile-code-sign-in.md).

## Context

`Talk.owner` is the only person of a talk. It carries both the rights and the public name. `MaterialOffer` already stores proven accounts without creating a local user.

## Goals / Non-Goals

**Goals:** one mechanism for naming, consent and persons without an account; `Talk.owner` keeps its meaning.

**Non-Goals:** roles, shared rights, proof of consent in a legal sense.

## Decisions

- **One table `Speaker`:** random UUID as key, talk, name (at most 100 characters), `acct` (empty without account), state, time of the answer, time of adding. States: `open`, `agreed`, `vouched` (owner confirmed), `declined`. `agreed` and `vouched` are public. At most ten persons per talk. The owner is not in the table, so existing talks need no data migration.
- **The key is the link:** `/mitvortragend/<uuid>/`. 122 random bits cannot be guessed, removing the row makes the link invalid, and the owner can copy it again at any time. A signed token would add nothing. The key appears only on the owner's pages and on the page of the link itself.
- **Account as text, not as user:** the link page asks for the need `consent` (profile only like `offer`, OAuth or profile code) and stores the proven account like `MaterialOffer`. No local user is created for co-speakers. Signing in returns to the link page; linking is a second, explicit click.
- **Only POST changes something:** messengers fetch links. The page sends `noindex` and `no-store`, has a neutral title and no preview data. The site-wide `Referrer-Policy: same-origin` already keeps the address from other sites; `no-referrer` would break the CSRF check of the form.
- **Preview:** the newest ready version, with the pictures served below the link address. Not for declined persons. Once the talk is published, the page leads to the public talk instead, so drafts of corrections stay private.
- **The gate is in `publishing.publish()`,** inside its transaction, so that no caller can pass it. The view shows the names that are missing. The archive import reports a draft that got co-speakers meanwhile as failed and goes on.
- **State changes in one place** in `publishing.py`, conditional on the current state: a confirmation by the owner must not overwrite a refusal that arrives at the same moment. Each change that affects public names renews the search index in the same transaction.
- **One rule for public talks of an account:** owner, or linked with a public state. Profile, filter and groups use it. A subquery instead of a join, because a join would multiply the counted slides. The worker also collects pictures of linked accounts.
- **Rights stay with the owner:** `access.is_owner`, events, material and hiding are unchanged.

Alternatives considered: several owners (every right would need a rule for disagreement); the owner enters accounts (typing errors, strangers named, a message needed); an own page for everyone who signs in (excludes persons without an account).

## Risks / Trade-offs

- [The owner knows every link and can answer without an account] → Accepted: such an answer proves no more than the owner's confirmation. Only a linked account is proof. The owner remains responsible.
- [A link that is passed on shows the private preview] → The page for copying says so; removing the person ends access.
- [Links in log files] → Our access log masks them. A reverse proxy in front may still log them; its log is as sensitive as the drafts.
- [A stranger links their account through a passed-on link] → The owner sees the account in the list and can remove the person.
- [The owner removes a person who declined and publishes their content anyway] → Software cannot decide this. The confirmation of rights applies; administrators can delete the talk.
- [Someone is named without knowing it, confirmed by the owner] → Report to the operator, who can delete the talk. Removing single names by administrators only when needed.
- [A linked account is lost] → The owner removes the person and adds them again.
- [Mentions make the announcement long] → The text is prefilled only and shortened by the owner; names that do not fit into 450 characters are left out of the suggestion.

## Migration Plan

One migration that creates the table. Nothing changes for existing talks. Rolling back removes the table and with it names and answers; the names stay in the search index until a talk is indexed again, so index the affected talks after a rollback.

## Verification

Tests for each scenario, including foreign access, GET without effect, and a refusal at the same moment as a confirmation. `make check`, `make smoke`, new pages at desktop and phone width.
