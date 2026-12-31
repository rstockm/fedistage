## 1. Sign-in at the home service

- [ ] 1.1 Read the software name from NodeInfo and choose scopes and way; renew unsuitable registrations. Test with fake Pixelfed, Akkoma and Friendica.
- [ ] 1.2 Let `read` prove identity without storing the token; no revoke at Friendica. Test both.
- [ ] 1.3 Accept the additional profile links. Test one per service and invalid ones.

## 2. Profile code

- [ ] 2.1 `profile_code.py`: create and check the code. Test found in description and field, missing, expired, used, too many checks, foreign `id`, group.
- [ ] 2.2 Page, address and shared completion of both ways. Test return to the task, session binding and same owner for both ways.
- [ ] 2.3 Offer the code after an OAuth error or cancellation; explain missing actions for accounts without OAuth. Test both.
- [ ] 2.4 Texts in German and English.

## 3. Completion

- [ ] 3.1 Update README, `docs/schnittstellen.md` and the status of ADR-0020 after approval.
- [ ] 3.2 `make check` and `make smoke`; view the page at 320, 390 and 1440 px.
- [ ] 3.3 With real accounts, together with the maintainer: sign in and upload with Pixelfed and PeerTube, if possible Friendica, Lemmy and Misskey. Record the result per service in issue #3; the README names only proven services as proven.
