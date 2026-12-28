# Probe 1.2: The conversation across two servers

**As of:** 24 December 2026 · **Status:** real run carried out. Conversation complete, one finding on comment likes.

This probe checks the core assumption of the [MVP](../projektplan.md): is the public conversation thread on the speaker's home server enough to show Sam's question, Lea's reply, Sam's follow-up and Jo's reply, including reactions, in the player? The script [`scripts/probe-conversation.py`](../../scripts/probe-conversation.py) plays through the story via the documented Mastodon API methods and then compares the view of the origin server with the originals on the home servers.

## What the probe needs

- **Three test accounts on at least two independent servers** that offer the Mastodon API:
  - **Lea** (speaker, origin server): publishes main post and image reply.
  - **Sam** (other server): asks below the image, reacts and replies to Lea.
  - **Jo** (further server, ideally a third one): asks Sam below the image and reacts. Jo may be on Sam's server; not on Lea's server.
- **Public profiles** and public posts. No protected accounts, no closed federation, no muted or blocked counterparts.
- **Approval** by the operators of the test accounts and servers for these public synthetic posts.
- One **token per account** with at least these scopes:
  - Lea: `read:accounts`, `read:search`, `read:statuses`, `write:statuses`, `write:media`
  - Sam: `read:accounts`, `read:search`, `read:statuses`, `write:statuses`, `write:favourites`
  - Jo: `read:accounts`, `read:search`, `read:statuses`, `write:statuses`, `write:favourites`

  In the Mastodon interface, the read scopes can also be covered by `read`. Reblogging needs `write:statuses`. The tokens are used only for the probe and are not stored in the repository. A token is created in the Mastodon interface under **Preferences → Development → New application**; the redirect URI is arbitrary for this probe (e.g. `urn:ietf:wg:oauth:2.0:oob`), and the displayed access token is copied.

## Providing tokens

The tokens are read as environment variables. Best in a file outside the repository with mode `0600`:

```sh
cat > /tmp/opencode/fedistage-probe.env <<'EOF'
FEDISTAGE_PROBE_LEA_URL=https://lea.example
FEDISTAGE_PROBE_LEA_TOKEN=…
FEDISTAGE_PROBE_SAM_URL=https://sam.example
FEDISTAGE_PROBE_SAM_TOKEN=…
FEDISTAGE_PROBE_JO_URL=https://jo.example
FEDISTAGE_PROBE_JO_TOKEN=…
EOF
chmod 600 /tmp/opencode/fedistage-probe.env
set -a; . /tmp/opencode/fedistage-probe.env; set +a
```

No tokens are written to `state.json` or to the report. The state folder is created with mode `0700`.

## Procedure

```sh
python3 scripts/probe-conversation.py
```

The script does step by step what the plan describes for FediStage:

1. It checks tokens, accounts and server versions. Lea and Sam must be on different servers, Jo not on Lea's server.
2. Lea creates the public main post. Then she uploads the synthetic test image [`scripts/probe-slide.png`](../../scripts/probe-slide.png) with alt text and posts it below as a direct image reply with permanent link.
3. Sam resolves the image reply via search on their server and asks publicly below the image. Lea resolves Sam's question on her server and replies in the player. Sam replies to Lea's reply; Jo to Sam's first question.
4. Between the steps, the script observes the public `context` of the main post **without a token** on Lea's server. It records when which post appears, whether a `Mastodon-Async-Refresh` header leads to further fetching and whether all five replies arrive.
5. Sam and Jo set likes and boosts on the talk via their home servers, Sam additionally a like on the image and on Lea's reply, Jo a like on Sam's question. Then it waits until the origin server shows the expected numbers.
6. Finally, the script compares the thread on Lea's server with the originals on the respective home servers: completeness, duplicates, direct predecessors, authors, visibility, image including alt text and link, as well as likes and boosts.

All posts carry the identifier `[FediStage-Test 1.2 <run ID>]` and link to reserved `.example` addresses. No real talk data are published.

## Result and report

The run ends with exit code `0` for **PASSED** and `1` for **FAILED**; `2` means an input or usage error. By default the report is located under `/tmp/opencode/fedistage-probe-1.2/`:

- `report.md` – readable report with tree, checklist, reaction counts and fetch log
- `report.json` – the same data in machine-readable form
- `state.json` – mapping of the created posts for resuming and clean-up (without tokens)

An aborted run can be resumed by calling the script again with the same state folder. Posts already created are reused via their stored identifiers and `Idempotency-Key`, not posted twice.

**Limits of the report:** It reflects the state at the time of fetching. Public reaction counts can be differently up to date across servers. Missing posts or differing counts are findings. The anonymous fetch corresponds to the planned anonymous reading view; if the server refuses it, the script continues reading with Lea's token and records this as a failure in the check “Origin server returns the context without a token”.

## Clean-up

The test posts are public and remain until they are explicitly removed:

```sh
set -a; . /tmp/opencode/fedistage-probe.env; set +a
python3 scripts/probe-conversation.py --cleanup
```

This deletes all six posts via the home servers of their respective authors (with `delete_media=true`), Jo's reply first, the main post last. Copies on remote servers may linger briefly. Afterwards, do not use `state.json` for a new run any more; the next call automatically starts a new run.

## Real run of 24 December 2026

Run `fs12-4784c2`. Lea on chaos.social (Mastodon 4.7.10), Sam on openbiblio.social (4.7.10), Jo on mastodon.social (5.0.4). The test posts were deleted afterwards.

```text
Main post (Lea)
└─ Image reply slide 17 (Lea)
   └─ Sam's question
      ├─ Lea's reply
      │  └─ Sam's follow-up
      └─ Jo's reply
```

| Check | Result |
|---|---|
| All posts in the thread without a token, no duplicates | OK, 18 s after the last post at the latest |
| Direct predecessors, authors, visibility | OK |
| Image, alt text, permanent link | OK |
| Likes and boosts on the talk | OK, 2 each |
| Likes on comments | **Deviation:** Jo's like on Sam's question shows on openbiblio.social (1), not on chaos.social (0), also on re-check |

**Finding:** A like goes to the server of the liked post. The numbers on remote comments are therefore incomplete on the origin server. Likes on Lea's own posts were complete.

**Not shown:** Lea and Sam follow each other. This may have favoured the delivery of Jo's reply to chaos.social. A run without follow relationships to the origin server is still pending. The test replies also contained no `@` mentions, as Mastodon interfaces usually pre-fill them.

**Decision:** Query likes and boosts per comment from the comment's server ([ADR-0007](../adr/0007-statistik.md)).

## Run with the app's code

On 24 December 2026, the story was additionally run through the views of the finished app (`scripts/live-check.py`): upload the demo PDF, publish, announce, post slide 17 as image, question, reply, follow-up, likes. The speaker account was a test account on mastodon.social, plus one account each on openbiblio.social and chaos.social. All checks were successful, including the like on the second account's question; the five test posts were deleted. The services' consent page in the browser was skipped (prepared tokens).
