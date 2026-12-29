# Tasks

One pull request for #44. All steps are local work; no migration.

## 1. Suggestions

- [x] 1.1 `suggest.py` with rules for title, language, date and event – Evidence: unit tests with invented text, including several dates, impossible date, no text, long text and HTML
- [x] 1.2 Read page 1, subject and keywords in the sandbox and store the values with `ready` – Evidence: tests with PDF, PPTX and ODP, a file without text, a failing reader, an archive import and the demo command staying unchanged
- [x] 1.3 Event matching limited to published and own talks – Evidence: test with another person's draft

## 2. Form and preview

- [x] 2.1 Upload view without title and language; new version takes both from the published one – Evidence: view tests for new talk, new version and unchanged details
- [x] 2.2 Language select and hint in the private preview – Evidence: test that both languages are saved and published
- [x] 2.3 Drop area with automatic transfer, ordinary field without JavaScript – Evidence: `make smoke` for drop, choose, wrong type, several files and without JavaScript; layout at 320, 768 and 1440 px; screenshot in the pull request

## 3. Finish

- [x] 3.1 New English texts in `django.po` (affected lines only), README and `docs/ux/erstes-hochladen.md` – Evidence: review
- [x] 3.2 Adapt `tests/smoke.py`, which fills the title in step 1 today, and check the suggested title of the demo deck – Evidence: `make check` and `make smoke` green

## 4. Follow-up after the first trial

- [x] 4.1 Upload screen typography, one surface as the button – Evidence: screenshots at 390 and 1440 px
- [x] 4.2 Newest slide beside the progress bar – Evidence: view test, screenshot
- [x] 4.3 Date picker, event and tag search – Evidence: `make smoke` with and without JavaScript, view test for what is offered
- [ ] 4.4 Version 0.2.26, merge and roll out to the test instance – Evidence: green CI, `/health/` after the update
