# Design

## Context

Affected ADRs: [0004](../../../../docs/adr/0004-dokumentimport.md) (isolated document processing), [0005](../../../../docs/adr/0005-folienadressen.md) (published versions are immutable). No new ADR.

Today `views_studio._accept_upload` takes title (or the file name) and language from the form. The worker renders the slides, and `draft.html` shows the details form only for a talk that has never been published.

Measured on 29 December 2026 with 37 real talks exported as PDF, locally, against their known data:

| Source | Result |
|---|---|
| PDF metadata `Title` | 20 files have one, 2 match; typically "PowerPoint-Präsentation" |
| Largest type on page 1 | 28 of 37 match the real title; most others are also usable |
| PDF creation date | 22 of 33 dated talks within 31 days |
| Full date on page 1 | found by a rough pattern in 13 of 33; correctness not checked |
| Event written on page 1 | 3 of 31 |

## Decisions

### Suggestions are written into the draft

The worker stores what it finds in `Version.title`, `Version.language` and the empty fields `Talk.date`, `event`, `description` and `tags`, in the same transaction that sets the version to `ready`. A draft is private and cannot be edited before it is ready, so the existing preview works as it is.

This happens only if the talk has no published version and no `Origin`, and the version still carries the title made from the file name. Archive imports and the demo command bring their own values and are therefore never changed. A shared function makes the file-name title for both the view and this check.

Rejected: a separate store of suggestions (table or file). It needs a migration or a second path through `storage.py` and only adds the ability to mark single fields. One sentence on the preview is enough.

### Where the values come from

A new module `suggest.py` turns tool output into values. The tools run in the existing sandbox with its limits.

| Value | Rule |
|---|---|
| Title | `pdftotext -bbox-layout` of page 1: the lines at least 85 % as high as the highest one, in reading order, at least three letters and not vertical. More than four such lines are running text. Otherwise the file name. |
| Language | Count frequent German and English words in all slide texts. A clear winner counts, otherwise the language of the page at upload time. |
| Date | Page 1 only: `25.03.2025`, `2025-03-25`, `25. März 2025`, `March 25, 2025`, `März 2025`. Of a range of days only the month. Exactly one distinct date, checked by `dates.parse`. |
| Event | Events of published talks and of the owner's own talks, at least four characters, found on page 1 as whole words, ignoring case and line breaks. The longest wins. |
| Description, tags | `Subject` and `Keywords` from the `pdfinfo` output that the import already reads. |

LibreOffice carries subject and keywords of PPTX and ODP into the PDF, as the import tests show. Values are cut to the same limits as manual input (`publishing.save_details` applies them).

Not used: the `Title` metadata (see above), the creation date (a third is off by more than a month and would be easy to publish unnoticed) and `Author` (the talk appears under the account name).

### Upload form

One template for a new talk and a new version. A `label` styled as drop area wraps the file input, which stays focusable. `app.js` puts a dropped file into the input, submits with `requestSubmit()` into the existing upload with progress, hides the button and stops the browser from opening a file dropped next to the area. Type and size are still checked by the server.

For a new version the view copies title and language from `talk.current`, or else from the latest ready draft (the PDF offered instead of a Keynote file).

### Preview

The form gets a language select next to the title and a hint to check the values. Everything else stays.

Measured again with the finished rules on the same 37 PDFs: title 27 right, 2 none, 8 different; date 14 of 15 comparable hits in the right month; language 34 right, 1 wrong, 2 open.

### Progress and input widgets

The status answer already has `done`; the page loads the existing owner-only draft image of that slide. The card of a slide is written after its image, so a counted slide is complete. Date picker and comboboxes are own vanilla JavaScript in `static/pickers.js` and fill the unchanged form fields, so the server contract and the no-script form stay. Suggestions are rendered into the page as JSON from `access.known_talks`.

## Failure behaviour

- Any error while reading suggestions is logged without content and leaves the values empty. It never fails the import.
- Oversized or unreadable tool output counts as such an error.
- A wrong suggestion is corrected in the preview. Publishing is still a deliberate step with the rights confirmation.

## Permissions and data flow

No new request, address or permission. Values come from the uploaded file and stay in the private draft until publication. Event matching never uses other people's drafts.

## Verification

Unit tests for the rules with invented text, including the hostile cases. Import tests with real tools for PDF, PPTX and ODP and for a file without text. View tests for new talk, new version, foreign account and archive import. `make check`, `make smoke` with drag and drop and without JavaScript, layout at 320, 768 and 1440 px.

## Later

The link to a recording belongs in step 2 and should fill the same empty fields. This is a comment on #42, not part of this change.
