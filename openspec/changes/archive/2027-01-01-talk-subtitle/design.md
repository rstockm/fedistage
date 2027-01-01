## Context

The title lives on `Version`, for the current version correctable under "Manage" (`editable-details`); date, event and description live on `Talk` and are editable there too.

## Decisions

- **`Talk.subtitle`**, not `Version.subtitle`: existing talks can get one without a new version. Trade-off: as with date and event, older versions show the current subtitle beside their own title.
- The field belongs to the details and sits directly below the title, in the draft and under "Manage". A draft of a further version does not show it, like the other details.
- **Suggestion:** from the same `pdftotext -bbox-layout` output as the title. Candidate: the largest lines below the title lines, at most two, not a date, not containing `@` or a web address; otherwise empty. It is filled under the same guard as the title suggestion.
- **Display:** one shared style (`.subtitle`, muted, body font) using existing variables. `<title>`, `og:title`, image alt texts, the admin list and confirmations keep the title only.
- **Announcement:** the suggested text leaves the subtitle out if it would not fit into the post otherwise.
- **Search:** add the subtitle to the details indexed with the first slide; saving the details already needs to re-index.

## Risks

- A wrong suggestion (e.g. the speaker's name) → it is only a draft value the presenter sees and can delete.
- Rollback: the migration only adds a column with an empty default; older code ignores it apart from inserts, which Django's default handling must cover (check before release).
