## Context

`publishing.discard` already deletes unpublished versions. `Talk` cascades to versions, slides, posts, offers and `Origin`; the FTS table does not cascade. Accounts have no password. See ADR 0015, ADR 0003 and ADR 0005.

## Decisions

- **Role:** Django's `User.is_staff`, set by `manage.py set_admin name@domain [--remove]`. No `django.contrib.admin`: it brings its own UI and forms that would bypass search index and files. `docs/betrieb.md` planned `set_moderator`; it is renamed.
- **One function** `publishing.delete_talk(talk)`: in one transaction remove search rows, remember the origin URL, delete the talk; then remove `FILES_DIR/<talk_id>` and the pending vector requests. A failure to remove files is logged and shown to the person deleting.
- **One rule** `access.may_delete(request, talk)`: author or `is_staff`. No other permission changes.
- **Pages:** `/p/<uuid>/loeschen/` (GET confirms, POST with checkbox and CSRF deletes), linked from the manage page, "Meine Vorträge" and `/verwaltung/`. Own templates following the style guide.
- **Tombstone:** new table `DeletedOrigin(url, deleted_at)`, nothing else kept about the talk.
- **Permanent:** a talk address answers 404 afterwards, unlike withdrawal (410).

## Risks / Trade-offs

- No undo → separate page, explicit checkbox, withdrawal stays as the mild option.
- Worker writes while files are removed → the worker already notices a missing version; test both import and vector jobs.
- Backups and caches elsewhere may still hold copies → stated in `docs/betrieb.md`.
- Whoever controls an administrator's home account controls the role → grant sparingly, revocation is immediate.

## Migration Plan

Additive migration. Rolling back the code leaves an unused table; deleted talks do not come back without a restore.
