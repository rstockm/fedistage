# Proposal

## Why

Lea built "Licht über dem Hackspace" in Apple Keynote. Today she has to export it first, and FediStage rejects the `.key` file.

## What Changes

- `.key` files can be uploaded like PDF, PPTX and ODP.
- Skipped slides, switched-off title and text boxes and presenter notes stay private.
- The result is an approximation of what Keynote shows. The private preview says so and offers to upload a PDF export instead.

Non-goals: pixel-exact rendering, animations and builds, videos, Keynote package folders, the formats before Keynote 6, password-protected files, a conversion service on a Mac.

## Capabilities

### New Capabilities

- `keynote-import`: from a Keynote file to a private draft that shows nothing the presenter has hidden.

### Modified Capabilities

None (`openspec/specs/` is still empty).

## Impact

New `apps/talks/keynote.py`, `importer.py`, `views_studio.py`, upload and draft templates, `django.po`, tests with a small Keynote fixture, README and ADR-0004. No migration, no new dependency, no new system package.
