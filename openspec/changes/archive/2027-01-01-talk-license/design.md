## Context

Title and language live on `Version` and can be corrected for the current version (`editable-details`); date and event live on `Talk`. No ADR: the field is additive and easy to change.

## Decisions

- **`Version.license`**, a short key such as `by-sa-4.0`: a later version with another license leaves the older one as it is. Empty means "no license given" and remains possible only for talks from before this change, archive imports and drafts from before it.
- **`licenses.py` is the one source** for names, elements, links and texts. The model has no `choices`, so that another license needs no migration. Views accept only known keys.
- **Preset:** the license of the newest version of the account that has one, otherwise CC BY-SA 4.0. No extra field on the account. A new version of a talk starts with the license of that talk. The preset is only shown; the license is stored when the presenter saves or publishes. So a license in the database is always somebody's choice, also after a rollback.
- **Consent:** nobody but the speaker licenses slides. Publishing from the draft is refused unless the form itself sends a license, and the confirmation names it (without script it points to the list). Existing talks are not changed; "Manage" shows that no license is chosen, and saving other details keeps it that way.
- **Changing:** through `publishing.correct`, like the title: only the current version, never with an outdated form. The form also sends the license it was opened with; an old tab that saves only a title does not bring back a license changed since. Drafts that copied the old license follow. Creative Commons licenses cannot be revoked, so the form says that people who already have the slides may go on using them.
- **Co-speakers:** the invitation shows the license before they agree to be named. Changing it later does not ask them again: the agreement is about the name, and the page says that the owner can change the license.
- **Picker as progressive enhancement:** the posted value is a `<select>`. `license.js` hides it and operates it through the frame. BY belongs to every other element; SA and ND exclude each other; nothing selected is CC0. Every automatic change is explained.
- **Symbols are our own:** the Creative Commons policy forbids altered versions of its icons.

## Risks

- A preset free license can be overlooked → it is the headline of its own area, the confirmation names it, and the upload page announces that a license is needed.
- Speakers who may not license their slides cannot publish → accepted by the maintainer; the upload page says so early.
- Rollback: the migration only adds a column with a database default; the previous release ignores it and can still insert versions.
