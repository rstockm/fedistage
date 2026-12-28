# ADR-0013: Run uploaded HTML slides only on an isolated origin

- Status: Proposed
- Date: 2026-12-29
- Responsible: identity and security
- Affected guideline: GUIDELINES.md §§3.2, 8; DATA-GUIDELINES.md §§5–7; OPERATIONS-GUIDELINES.md §§3, 6
- Supersedes: none
- Superseded by: none

## Context

Some speakers present HTML slides, for example made with reveal.js or their own kit. Animations, click steps and notes are lost in the PDF export. The stage mode proposed in [ADR-0012 (draft)](https://github.com/rstockm/fedistage/pull/31) could show such slides, but FediStage would then run uploaded scripts for the first time. Today every page forbids foreign scripts and all framing.

This ADR decides whether and under which conditions that is acceptable. It depends on ADR-0012. The public player ([ADR-0011, draft](https://github.com/rstockm/fedistage/pull/25)) stays free of uploaded scripts.

## Threat model

**To protect:** sessions and Fediverse tokens, drafts and private notes of others, the ability to act as the signed-in person, the reputation of the domain, and a running performance.

**Who could cause harm:**

- An account holder who deliberately uploads a hostile package. Anyone with a compatible Fediverse account can sign in.
- An honest speaker whose template or library contains hostile code.
- A third party who obtains the address of a package file.

| Threat | Measure | Remaining risk |
|---|---|---|
| Script acts as the signed-in person or reads other data | Separate origin without cookies, plus sandbox | A browser flaw that breaks both |
| Package opened directly, for example as a phishing page | Expiring signed address, only as a frame of the stage page, sandbox also on the response | Old browsers without `Sec-Fetch-Dest` are refused |
| Script sends data out | Policy permits only files from the package; stage page limits where the frame may navigate | **WebRTC gets through** (see probe) |
| Forged or excessive messages to the stage page | Check sender window, types, ranges, size and rate | Wrong but valid slide numbers |
| Package blocks the browser | Black screen and exit in a separate window, fallback to slide images | **Stage page can freeze** (see probe) |
| Hostile ZIP file | Unpack in the import sandbox with limits | – |

## Decision

Proposed: permit HTML slides **as an optional, private stage file, on a separate origin, switched off by default**. Implement only after the stage mode of ADR-0012 works with image slides.

**Role.** PDF, PPTX or ODP remains the published version and the source of search, link cards and citations. The HTML package is only an addition to it. Only the owner's stage page runs it. Neither the public player nor the remote does.

**Separate origin.** The operator sets `STAGE_ORIGIN`, a second host name such as `stage.example.org`. It serves only package files, never sets cookies, and the main host never serves package files. Session cookies stay bound to the main host. Without this setting, HTML upload is not offered; everything else works.

**Isolation.** Both layers are mandatory:

- The stage page embeds the package in `<iframe sandbox="allow-scripts">`, never with `allow-same-origin`, and limits `frame-src` to the address of this one package. Only the stage page gets this exception.
- Every package response carries `Content-Security-Policy` with `sandbox allow-scripts`, `default-src 'none'`, exceptions only for the address of the same package, `form-action 'none'`, `base-uri 'none'` and `frame-ancestors` limited to `PUBLIC_ORIGIN`. It also carries `nosniff` and `no-referrer`. `X-Frame-Options` is omitted only here. All other pages keep `frame-ancestors 'none'`.

**Access to files.** Each stage session gets a signed address that is valid for that version only and expires with the session. `index.html` is delivered only with `Sec-Fetch-Dest: iframe`. Withdrawal answers with `410`. Fonts need `Access-Control-Allow-Origin: *`, because the isolated page has no origin of its own; the signed address remains the protection.

**Messages.** The frame receives only slide, click step and black screen; never keys, names or the address of the remote. It reports position, titles, step counts and notes. The stage page accepts messages only from the window of its frame, since the reported origin is always `null`. It checks types and ranges, limits length and rate, and displays texts only as plain text. Notes reach a remote only with the separate permission required by ADR-0012.

**Package limits**, as a starting point for the review: the existing upload limit of 100 MB, 300 MB unpacked, 2,000 files, no nested archives, no links, no paths outside the package, and only listed file types. Unpacking runs in the [import sandbox](0004-dokumentimport.md).

## Alternatives

- **Same host with sandbox only:** saves operators a second host name. In our probe it also isolated the page, but the session cookie was sent with the package page, and in WebKit with one of its files too. A single missing header would then expose the application. Rejected.
- **Separate origin without sandbox:** scripts would get storage and could affect other packages on the same origin. Rejected.
- **A separate origin per package:** strongest separation between packages, but needs a wildcard certificate. The sandbox already gives each page its own opaque origin. Reserve.
- **No uploaded HTML, PDF only:** no new risk and no operating effort. Animations, steps and notes are lost on stage. This remains the state until this ADR is accepted, and permanently if the remaining risks are not acceptable.
- **Slides stay on the laptop, FediStage only relays the position:** no foreign scripts on our server and no size limit, but speakers need a local program. Worth another look if this ADR is rejected.
- **Remove or check scripts on upload:** without scripts the slides do not work, and hostile code cannot be detected reliably. Rejected.

## Probe

29 December 2026, throwaway servers on macOS outside FediStage, a synthetic hostile package with the headers described above. Chrome 159, and the Playwright builds of Firefox 162 and WebKit 27.2; these can differ from the released Firefox and Safari. Each run on the same host and on a separate one.

| Attempt by the package | Chrome | Firefox | WebKit |
|---|---|---|---|
| Read cookies, storage, surrounding page | blocked | blocked | blocked |
| Request to the app; request, image, beacon, form or frame to an outside server | nothing arrived | nothing arrived | nothing arrived |
| Open a window, redirect the stage page | blocked | blocked | blocked |
| Navigate its own frame to an outside server | **arrived**; blocked with `frame-src` | **arrived**; blocked with `frame-src` | **arrived**; blocked with `frame-src` |
| WebRTC to an outside server | **arrived** | nothing arrived | **arrived** |
| Longest stall of the stage page during a 2.5 s endless loop | 22 ms | **2.5 s** | **2.5 s** |

What follows from this:

- The policy of the package alone is not enough; the stage page must restrict `frame-src` as well.
- WebRTC packets left the browser although the policy contained `webrtc 'block'`. A package can therefore reveal its own content and the network address of the presenting device. It has no access to anything else, because it receives nothing confidential. The Firefox result does not prove protection.
- A separate host did not prevent the freeze. In Firefox and WebKit, a button on the stage page cannot rescue a blocked performance.

An earlier probe in Chrome with a real presentation is described in ADR-0011. reveal.js and Slidev exports, phones, real domains with HTTPS and the ZIP check are untested.

## Consequences

- Operators who want HTML slides need a second host name and certificate, on both [ways of operation](0008-betriebswege.md).
- Speakers upload two files and keep them consistent themselves. Packages must bring everything along; content from a CDN does not load.
- Needs a migration for the stage file and a data protection note: a package can disclose the presenter's network address.
- Uploading requires a clear warning to use only slides and templates one trusts.

## Verification

Before enabling it in any installation:

- Repeat the probe as an automated test against FediStage itself, with released Chrome, Firefox and Safari, on two real host names with HTTPS.
- Check direct access, expired and foreign addresses, withdrawal, and that the main host never serves package files and the stage host never serves anything else.
- Reject ZIP files with path traversal, links, excessive unpacked size and disguised file types.
- Send invalid, oversized and very frequent messages to the stage page.
- Present a complete talk with a reveal.js export and one with another kit. During it, block the package on purpose and continue with the slide images.

Questions for the review:

- Is the remaining WebRTC risk acceptable, or does it rule out HTML slides?
- Is a mandatory second host name reasonable for operators?
- Is switching to the slide images enough if a package freezes the browser?

## Supersession

Decide anew if a supported browser breaks the isolation, if a package needs more rights than described here, or if HTML slides are to be shown publicly.
