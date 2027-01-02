# Tasks

Order matters: each step can be checked and merged on its own. Only one open pull request with the `migration` label at a time.

## 1. Before the code

- [ ] 1.1 #36 agreed and link to the recording merged – Evidence: merged pull request
- [ ] 1.2 Confirm server requests and NumPy, answer the open question in `design.md` – Evidence: comment by the maintainer in this pull request
- [ ] 1.3 One comparison method for both sources, probe with at least five further recordings from PeerTube and media.ccc.de – Evidence: hits, time and memory in `docs/proben/`

## 2. Times by hand or as a list

- [ ] 2.1 `Cue` with migration, enter, paste, change and release; label `migration` – Evidence: tests for owner, foreign account, faulty lines, new version, withdrawal
- [ ] 2.2 "Ansehen ab …" in the player for media.ccc.de and PeerTube – Evidence: `make smoke` with and without JavaScript, screenshot in the pull request

## 3. Suggestion

- [ ] 3.1 Matching as a module without network and Django – Evidence: tests with generated pictures for all cases in `design.md`
- [ ] 3.2 Adapters for voctoweb and PeerTube with limits – Evidence: tests with recorded answers of both, foreign and non-public host, redirect, oversized and broken files
- [ ] 3.3 Job in the import worker – Evidence: tests for restart, failure and priority of imports
- [ ] 3.4 Mark slide areas – Evidence: tests for invalid corners, `make smoke`, operation by keyboard
- [ ] 3.5 Check page with frame and slide side by side, uncertain places highlighted – Evidence: `make smoke`, screenshot, operation by keyboard

## 4. Finish

- [ ] 4.1 German and English texts, `docs/schnittstellen.md`, README – Evidence: review
- [ ] 4.2 `make check` and `make smoke` – Evidence: both green on Linux

## 5. Only when asked

- [ ] 5.1 Listen next to the slides: own proposal including mirrors, policy and privacy – Evidence: approval by the maintainer
- [ ] 5.2 Deployment to our own instance – Evidence: approval by the maintainer
