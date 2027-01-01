## 1. Data and input

- [x] 1.1 Add `Talk.subtitle` with migration `0007`; check that the previous release still runs on the migrated database
- [x] 1.2 Add the field to the details form (draft and "Manage"), save and validate it, re-index on change; tests including a foreign user

## 2. Suggestion

- [x] 2.1 Add `suggest.subtitle` and use it in the import without overwriting values; tests for the match and no-candidate cases

## 3. Display and reach

- [x] 3.1 Show the subtitle in player, cards, search hits, "My talks", slides and conversation pages; style rule in `static/app.css` and `docs/styleguide.md`
- [x] 3.2 Add it to `og:description`, the suggested announcement and the search index; tests
- [x] 3.3 Add the English strings (affected lines only) and update the README

## 4. Verification

- [x] 4.1 `make check`, `make smoke`, screenshots at desktop and phone width for the pull request
- [x] 4.2 `openspec validate talk-subtitle --strict --no-interactive`
