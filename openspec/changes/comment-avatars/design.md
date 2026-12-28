## Decisions

- The address is `account.avatar_static` from the context response that is read anyway: no extra API requests.
- FediStage passes the picture through (`/avatar/?ref=`), as for the header: readers' browsers contact no foreign server and the CSP stays `img-src 'self'`.
- `ref` is the address signed with the secret key, so the endpoint is not an open proxy. No database, no server-side storage.
- Fetched through the SSRF-hardened `http` layer; only PNG, JPEG, GIF, WebP up to 2 MiB; 5 s timeout.
- A picture that fails to load is removed by `app.js`, leaving the initial.
- `loading="lazy"` and a private browser cache of one day limit the requests.

## Trade-off

Every new reader costs one pass-through request per visible picture, on the same threads as the pages (2 workers x 4 threads). If slow picture hosts become noticeable at large talks, add a server-side cache or a concurrency limit.

## Verification

`tests/test_comment_avatars.py`, `make check`, `make smoke`, visual check.
