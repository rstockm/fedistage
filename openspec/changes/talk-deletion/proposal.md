## Why

A speaker who uploaded the wrong deck, or one with a colleague's phone number on slide 12, can only withdraw the talk today. Files and data stay on the server. Operators have no way at all to remove somebody else's talk, for example after a takedown request.

## What Changes

- The author and administrators can delete a whole talk permanently: all versions, slides, files, search entries and material offers.
- Withdrawn talks reappear in "Meine Vorträge" so that their authors can delete them.
- New administrator role, granted and revoked by a command on the server.
- New administration area `/verwaltung/` with a list of all talks and their deletion.
- A deleted archive import is not brought back by running the import again.

**Non-goals:** deleting posts in the Fediverse, a recycle bin, editing other people's talks, viewing other people's drafts, deleting accounts, a moderation or report workflow. Event management is the change `admin-events`.

## Capabilities

### New Capabilities

- `talk-deletion`: permanent deletion of a talk.
- `administration`: administrator role and administration area.

### Modified Capabilities

None in `openspec/specs/`. Extends the publication rules of `add-fedistage-mvp`, where only the account of the talk may remove it.

## Impact

Views, URLs, templates, `publishing.py`, `import_archive`, translations, `docs/betrieb.md`, `docs/schnittstellen.md`, ADR 0015. One additive migration (label `migration`).
