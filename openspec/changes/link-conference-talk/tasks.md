# Tasks

Each step can be checked and merged on its own. Only one open pull request with the `migration` label at a time.

## 1. Before the code

- [ ] 1.1 Answer the open questions in `design.md` – Evidence: comment by the maintainer in #36 or the pull request

## 2. Recognition

- [ ] 2.1 `http.Response.url` with the final address – Evidence: tests with and without redirect
- [ ] 2.2 `eventlink` for PeerTube and media.ccc.de – Evidence: tests with recorded answers, foreign host, missing fields
- [ ] 2.3 `eventlink` for pretalx, Hub and Fahrplan – Evidence: tests with shortened `schedule.json`, redirect to the Fahrplan, unknown code; a test that the module imports neither Django nor `apps`

## 3. Linking

- [ ] 3.1 `Publication` with migration, saving, replacing and removing in `publishing.py`; label `migration` – Evidence: tests for one link per role, foreign account, withdrawal
- [ ] 3.2 Field on the upload form and section in the private preview – Evidence: tests for empty, failed and slow lookup, new address when publishing, new version; `make smoke` with and without JavaScript, screenshot
- [ ] 3.3 Paste and confirm under "Verwalten" – Evidence: tests for altered, expired and foreign confirmation; `make smoke` with and without JavaScript
- [ ] 3.4 Links on the talk page – Evidence: `make smoke`, screenshot at 390 px and on the desktop in the pull request

## 4. Finish

- [ ] 4.1 German and English texts, `docs/schnittstellen.md`, README – Evidence: review
- [ ] 4.2 `make check` and `make smoke` – Evidence: both green on Linux

## 5. Only when asked

- [ ] 5.1 Try one real page per system – Evidence: result in the pull request
- [ ] 5.2 Deployment to our own instance – Evidence: approval by the maintainer
