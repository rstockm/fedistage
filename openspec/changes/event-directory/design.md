# Design

Architecture decision: [ADR-0017](../../../docs/adr/0017-shared-events.md).

- `Talk.event` stays as the name of the linked `Event`, so search, filters, grouping and export are unchanged. `events.update` renames the talks and re-indexes them.
- Events are matched by name without case and extra spaces. Two editions need two names.
- A right to edit comes from a published talk that is not withdrawn. A draft is not enough, or anyone could gain it by typing a name. Publishing a talk that names the event does grant it: accepted, admins can correct.
- Taking the name of another event is refused, except for admins: then both become one.
- The event page is 404 while the event has only drafts, except for admins.
- Admins are the accounts with `is_staff` (`manage.py set_admin`, ADR-0015); there is no second list.
- Deleting a talk removes the right that came from it. The event itself stays.

## Migration and rollback

The data migration creates one event per name and unifies spellings to the most frequent one. Rolling back removes the new table and column; `Talk.event` keeps the names.
