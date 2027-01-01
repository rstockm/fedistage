## Context

Date, event, description, tags and hashtag live on `Talk` and are editable under "Manage". Title and language live on `Version`, image descriptions on `Slide`; the code only writes them in the draft, because published versions count as immutable. That rule protects links and conversations: slide 17 of version 1 must stay slide 17 of version 1. It does not need a fixed title.

## Decisions

- **Narrow the rule instead of moving the fields.** Immutable are number, file, slides, order and reading text. Title, language and image descriptions may be corrected. Rejected: moving the title to `Talk`. It needs a data migration, touches every page that shows a title, and older versions would lose the title they were given under.
- **Only the current version.** Older versions keep their wording. This is the version visitors see, and it keeps the form simple.
- **Title and language** join the existing form "Angaben zum Vortrag", at the top. An empty title keeps the old one and an unknown language is ignored, both as in the draft.
- **Image descriptions** get their own collapsed section with its own save button: a talk may have a hundred slides, and a date correction should not submit them all.
- **One writing function in `publishing.py`** stores the values and re-indexes in one transaction. The view does not write to a published version itself.
- **Two tabs:** both forms carry the ID of the version they were shown for. If another version is current by now, nothing is saved and a message asks to check again. Otherwise descriptions would land on the wrong slides. The details form keeps what was typed but shows title and language of the version that counts now; typed image descriptions are lost in this rare case.
- **Open drafts:** a draft of the next version copied title and language at upload. If it still has the old value, it takes the correction too; otherwise publishing it would bring the typo back. A value changed in the draft stays.
- **Prepared announcement:** a text kept while signing in follows the corrected title, so that the old one is not posted.

## Order

Two small pull requests, each useful alone:

1. This change (no migration)
2. `talk-subtitle` (its own change, one migration)

With this change in place, title and subtitle of a talk are edited side by side under "Manage"; the trade-off noted in `talk-subtitle` no longer applies. The subtitle lives on `Talk` and applies to all versions, the title belongs to the current version.

## Risks

- **Misuse:** a presenter could give a talk with an existing conversation a different title. Accepted: the owner is already able to change description and event, or publish another version.
- **Copies outside:** posts already sent and link previews cached by other servers keep the old title. The form says so once the talk is announced.
- **Rollback:** no data structure changes; the previous release runs on the same database.
