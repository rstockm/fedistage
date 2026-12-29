## 1. Deletion

- [x] 1.1 `DeletedOrigin` and migration (test: migrate from 0003)
- [x] 1.2 `publishing.delete_talk` (test: database, search and files are empty, also during import and vector jobs)
- [x] 1.3 Skip deleted origins in `import_archive` (test: second run creates nothing)

## 2. Access and pages

- [x] 2.1 `set_admin` command (test: grant, revoke, unknown account)
- [x] 2.2 Confirmation page and permission (test: author, administrator, stranger, GET, missing checkbox)
- [x] 2.3 Links on the manage page and withdrawn talks in "Meine Vorträge" (test: listed and deletable)
- [x] 2.4 `/verwaltung/` talk list and menu entry (test: 404 for others, no access to drafts)

## 3. Finish

- [x] 3.1 English translations, only affected lines (check: `make check`)
- [x] 3.2 `docs/betrieb.md`, `docs/schnittstellen.md`, README (check: review)
- [x] 3.3 `make check` and `make smoke` including the deletion flow (evidence: output, screenshot)

## 4. Operation (only when asked)

- [ ] 4.1 Deploy and grant the role on the instance (evidence: administrator sees the area)
