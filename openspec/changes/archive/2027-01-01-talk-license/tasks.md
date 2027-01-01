## 1. Data

- [x] 1.1 Add `licenses.py` and `Version.license` with migration `0009`; the migration keeps a database default, so that the previous release can still insert versions
- [x] 1.2 Preset from the newest upload, license in `publishing.correct`; tests including older versions, outdated forms and a foreign user

## 2. Interface

- [x] 2.1 Picker in the draft and under "Manage" as enhancement of a plain list (`static/license.js`, `static/license.css`), desktop and phone
- [x] 2.2 License in the confirmation before publishing, announcement of the license on the upload page; tests
- [x] 2.3 License in the player; tests for both cases
- [x] 2.4 English strings (affected lines only), README, style guide and `docs/schnittstellen.md`
- [x] 2.5 License on the invitation of a co-speaker; tests

## 3. Verification

- [x] 3.1 `make check`, `make smoke` with the picker at desktop and phone width
- [x] 3.2 `openspec validate talk-license --strict --no-interactive`
