# Tasks

The task needs the `migration` label; no other migration may be open at the same time.

## 1. Data and rules

- [x] 1.1 Model `Speaker` with migration; verify: `tests/test_speakers.py`, no missing migrations in `make check`
- [x] 1.2 Add, remove, confirm, agree, link and decline in `publishing.py`, gate in `publish()`, search index; verify: tests for all transitions, refusal against confirmation, publishing with open and declined persons

## 2. Owner

- [x] 2.1 List with names, states, link to copy, confirmation and removal in draft and Manage; unsaved draft entries are kept; verify: view tests including foreign accounts
- [x] 2.2 Notice about refusals and removed names under "My talks"; verify: view test
- [x] 2.3 Co-speakers in the prefilled announcement; verify: test with linked account and plain name

## 3. Personal link

- [x] 3.1 Page with preview and the three answers, protective headers, `404` and `410`; verify: tests without account, GET without effect, no preview after refusal and none of later drafts
- [x] 3.2 Link an account through sign-in and return, both ways to sign in; verify: tests with `tests/fakemasto.py`, wrong account, same account twice, owner's account
- [x] 3.3 Remove the own name after publication; verify: test of page, profile, filter, groups and search

## 4. Public views

- [x] 4.1 All names on card and talk page; verify: view tests, no open or declined name in the output
- [x] 4.2 Profile, person filter, person groups and pictures for linked accounts; verify: tests including unchanged slide counts

## 5. Finish

- [x] 5.1 English texts, README, `docs/schnittstellen.md`, styleguide if a new element is needed; verify: `make check`
- [x] 5.2 `make smoke` extended by the way of Lea, Sam and Kim, screenshots at desktop and phone width; verify: run without findings
- [x] 5.3 Review with fresh context; verify: findings resolved or listed in the pull request
