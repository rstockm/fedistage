# ADR-0002: One Django service app per installation

- Status: Proposed
- Date: 2026-12-20
- Responsible: application development
- Affected guideline: GUIDELINES.md §§3.2, 4–6, 9; DATA-GUIDELINES.md §§1–2
- Supersedes: none
- Superseded by: none

## Context

The application needs server-side permissions, pages that search engines can read completely, and publications that can be edited collaboratively. New contributors should be able to start locally with a manageable set of tools.

## Decision

- Profile **Service App**. Python 3.13 or later, `uv`, Django 5.2 LTS, Gunicorn, Pillow and WhiteNoise for static app assets. Patch levels are in `uv.lock`. WhiteNoise serves no uploads.
- Django templates deliver complete pages, plus own CSS and a little vanilla JavaScript. **No HTMX, Tailwind or Node:** the few dynamic spots (import status, conversation, keys, swiping, copying a link) work without a framework and without a build step. No third-party CDNs.
- The player reacts directly in the browser. The slide address describes the confirmed selection.
- Django ORM and migrations keep the operational state in SQLite. Uniqueness and range checks in the database, short transactions, conditional updates with a revision number. A conflict returns `409` with the option to reload. No reliance on row locks.
- SQLite FTS5 holds a rebuildable local search index. Only this virtual table and its queries need encapsulated, parameterised SQL. Build and start check FTS5 support.
- Two synchronous web workers as the initial value and a separate serial [import](0004-dokumentimport.md). The home services handle federation. The player reads the [conversation](0010-gespraech.md) and the [reactions](0007-statistik.md) through their API.

## Alternatives

A static app cannot enforce cross-account permissions itself. An SPA with a separate API, an external search cluster or a second operational database increase the operating effort. We only examine an own animation library once a concrete attempt with browser means becomes too laborious.

## Consequences

Reading and navigation work even without the client script. The write throughput of a single SQLite database is limited. For now, search knows Unicode word boundaries, no language-specific morphology. The choice of versions is checked for support period and security updates before the first build.

## Verification

On phone and desktop, read the player during an import and search for a slide. Before the [public pilot](../betrieb.md), check resources, concurrent writes and restoration of the index.

## Supersession

Repeated write conflicts in normal operation, response times not met after measurement, or a real external client trigger a renewed architecture review.
