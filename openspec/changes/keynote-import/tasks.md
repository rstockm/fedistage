# Tasks

All steps are local work; no migration.

## 1. Import

- [x] 1.1 `keynote.py`: presented slides, hidden boxes, notes, fonts, media names – Evidence: tests with the fixture and invented objects
- [x] 1.2 Run it in the sandbox from `importer.py`, check the page count – Evidence: import tests in bwrap and Landlock, including old, damaged and unclear files

## 2. Interface

- [x] 2.1 Accept `.key` in form, view and messages – Evidence: view tests
- [x] 2.2 Hint and PDF upload in the preview – Evidence: view test, `make smoke`

## 3. Finish

- [x] 3.1 English texts (affected lines only), README, ADR-0004 – Evidence: `make check`
- [x] 3.2 `make check` and `make smoke` green

## 4. Operation (only after explicit approval)

- [x] 4.1 Deploy and import one Keynote file on the Cloudron (Landlock) – Evidence: 0.2.25 on 29 December 2026; the test fixture and a variant with a cut image ran through the import steps on the server without touching the database (LibreOffice 26.8.3.1). Not yet tried: a real talk through the web form.
