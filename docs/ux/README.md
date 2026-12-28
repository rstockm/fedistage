# FediStage from the users' point of view

**[One talk, many services, one conversation](fediverse.md)** and the [first upload](erstes-hochladen.md) are the text trial for the MVP. This overview also shows later ideas: embedding, export, downloads, moderation interface and private view counts. Click model and screenshots show the earlier state with per-slide counters and a simulated local discussion.

**Where do I manage my slides?** After signing in, choose **My talks** at the top. On your own talk, **Manage** leads to versions, material and withdrawal. Under **Requests** you find the suggestions from the audience. For unpublished talks there is **Continue draft**.

[Open click model](index.html) · [User journeys](#user-journeys) · [First upload in detail](erstes-hochladen.md) · [All views](#all-views) · [Permissions](#who-may-do-what)

**Draft with example data, not a running web app.** In the local copy, open `docs/ux/index.html` directly in the browser. On GitHub the HTML file is shown as source code. The top bar switches between **Profile**, **Discover**, **My talks** and **Moderation**. It belongs only to the model. When switching to the public view, the model shows the guest view. Forms, sign-in and publications are simulated; no data are transmitted or stored.

The public profile shows all released talks as a cover grid. In the model they are grouped by year and can be narrowed with the year filters. The same gallery serves speakers as **My talks**; there, private drafts, requests and the way to **Manage** are added.

## How the interface is structured

| Audience: profile | Audience: slide | Speaker: My talks |
|---|---|---|
| [![Click model on desktop: public profile with ten talks in a year grid and reactions from the Fediverse](profil.png)](index.html#profil) | [![Click model on desktop: slide 17, navigation, reactions per slide, reading text and discussion](player.png)](index.html#folie17) | [![Click model on desktop: private talk list with published talk, figures and draft](meine.png)](index.html#meine) |
| **Ten example talks in a year grid.** Newest first; the year filters work in the model without JavaScript. | **Discover → result → slide.** The shared link jumps to the spot. The earlier way of counting visible in the image is outdated. | **My talks → Manage.** The same grid with views, draft and Manage link; the public profile shows only released content. |

The interface is always dark, independent of the system setting. We associate presentations with darkened rooms; the colours of the slides themselves remain unchanged. Accent colours mark only actions and reactions.

### Navigation in the extended draft

```text
FediStage
├─ Discover → search → talk or specific slide
│                        ├─ Reading text, recording and material
│                        ├─ Share, discuss, embed slide, suggest material
│                        ├─ For the talk: like, boost, conversation
│                        └─ Person's name → public profile with year grid
├─ Upload (without account: explanation and sign-in)
│  └─ empty overview → file and details → processing → private preview → release
├─ My talks (year grid with filter)                      [signed in]
│  ├─ Continue draft → preview or fix errors
│  ├─ Requests → check link, accept or decline
│  └─ Manage → versions, material, discussion, downloads and withdrawal
├─ My suggestions → check status, take back              [identity confirmed]
└─ Account menu
   ├─ View public profile
   ├─ Account and language, sign out, delete account
   └─ Moderation → reports → individual case             [with role only]
```

On the phone the slide stays at the top. Below it follow navigation and “Share this slide”, then text and discussion. On wide screens the conversation can stand next to the slide. **My talks** remains directly reachable on mobile. Management becomes single-column; managing requires neither a swipe gesture nor a hidden context menu. The gallery shows two columns on mobile, one below 380 pixels.

| [My talks](index.html#meine) | [Manage](index.html#verwalten) | [Private preview](index.html#vorschau) |
|---|---|---|
| ![Mobile draft: talk list and entry point for uploading](meine-mobil.png) | ![Mobile draft: actions for a single talk](verwalten-mobil.png) | ![Mobile draft: private check before release](vorschau-mobil.png) |

## User journeys

The links lead to selected moments in the earlier click model. Each story has its own starting state. For the first demonstration, the [short acceptance list](../../specs/fedistage-mvp/SPEC.md) counts.

### 1. “I only remember the word Polarlicht.”

**Sam, without an account.** [Discover](index.html#entdecken) → [search result](index.html#treffer) → [slide 17](index.html#folie17) → **Share this slide**.

Sam sees the result with thumbnail, text excerpt, talk and slide number. While paging, too, the displayed likes, boosts and comments belong to the whole talk. Sam sends Jo the permanent address. A matching card already shows the slide in a supporting client. On opening it without signing in, Jo sees the same image and the same text. “Share talk” sends the main address. If there is no result, search term and filters are kept. For a withdrawn talk, the page explains the withdrawal.

**UX experiment:** Switch the transition on and off in the model. After moving from the spot to slide 16 and back to the result list, does Sam find the previous position again? This must also work with reduced motion.

### 2. “My talk is over. Where do I upload the slides?”

**Lea, here for the first time.** **Upload** → [entry](index.html#start) with account field → confirmation with the home service → [empty overview](index.html#leer) → [file and details](index.html#hochladen) → [private preview](index.html#vorschau) → [release](index.html#fertig).

**In detail:** [From the empty visit to the first publication](erstes-hochladen.md) describes zero state, connecting the account, empty overview, wizard, error cases and acceptance criteria.

“Upload” offers a field for the existing account. After confirming with her own instance, Lea sees the overview with exactly one upload action. Title and language are pre-filled. From **“File saved”** onwards, Lea can close the tab. Lea checks slides, reading text and usage rights. **Publish** creates version 1, address, profile and search entry. With **Announce in the Fediverse**, Lea can then send the talk post herself.

**If something goes wrong:** Cancelling the sign-in leads back to the entry. If the import fails, the draft stays private; Lea sees the reason and can choose another file.

### 3. “I have to correct the slides. Does Sam's link stay valid?”

**Lea, already signed in.** [My talks](index.html#meine) → [Manage](index.html#verwalten) → [New version](index.html#fassung) → check → release → [old citation](index.html#archiv).

Lea chooses the existing talk and inserts a slide before the spot. During the check, v1 stays visible. After release, the main address opens v2. Search finds “Polarlicht” on v2/18. Sam's old citation still opens v1/17 with a note about the current version. The service does not guess an automatic mapping between moved slides.

**Important distinction:** “Upload” creates a different talk. “New version” keeps talk, main address, material, likes and conversation. If the state changes in a second tab, Lea has to check the current state before releasing again.

### 4. “The recording is online. How do I add it?”

**Lea.** [Own talk](index.html#vortrag) → **Manage** → [Material](index.html#material) → check and save link → **View publicly**.

Recording, transcript, source code or further links belong to the talk. Lea checks the target domain. The recording also appears alongside older versions. “Watch from 12:43” belongs to the explicitly linked slide. An invalid URL stays in the form with an error message. [This is how Robin and Jo offer a recording and photos.](fediverse.md)

### 5. “I have a question about exactly this slide.”

**Jo, via Sam's link.** [Slide 17](index.html#folie17) → **Question on slide 17** → connect home account if needed → **Reply publicly**.

Jo can also reply to the image post directly in their own service. While writing in the player, the spot, the post being replied to and the text are kept. Only the deliberate click on “Reply publicly” sends the reply via the home service. The permitted replies appear indented and with a link to the respective original. Jo needs no talk management of their own. The reference to v1/17 is kept even after a correction. If the discussion is closed, the page explains the reason and leaves the text for copying.

### 6. Later: “I look after the conference programme.”

**Robin, without an account.** [Slide 17](index.html#folie17) → **Embed** → check start slide → copy HTML → check the [embedded player](index.html#einbettung) in the programme.

Robin tests on a smartphone: paging, a readable title and the link to the original work without signing in. The example stays on v1/17. After a withdrawal, the frame also shows the withdrawal. Embeds contain no account menus.

### 7. Before the public pilot: “What can I moderate myself?”

**Lea, as speaker.** [Manage](index.html#verwalten) → [Discussion](index.html#diskussion). Lea can hide a comment on her own talk or close the discussion on FediStage. The other comments remain readable. The number of visible comments updates. The visibility and deletion of remote originals are still decided by their service of origin.

**Kim, in instance moderation.** Account menu → [Moderation](index.html#moderation) → [check report](index.html#meldung) → measure with justification or dismiss report. A reported post is not deleted automatically before the decision. Contact of the reporting person and justification stay internal. The role gives no access to other people's drafts.

### 8. Withdrawal and later export: “I want to take my files with me or remove a talk.”

**Lea.** [Manage](index.html#verwalten) → [Downloads and export](index.html#downloads) → save private package → [check withdrawal](index.html#rueckzug).

After the withdrawal, the local addresses deliver [“Talk withdrawn”](index.html#weg). Lea keeps control over her already posted images and posts on her own home service. The model also shows the later idea of exporting all own versions before the withdrawal.

## Reactions from the Fediverse

**One set of numbers per talk.** The player shows the likes and boosts on the talk post as provided by the origin server, as well as the number of visible comments in the shared conversation.

- A copied link, a share dialogue and a mere sign-in confirmation change no number.
- “On this slide” shows the branches concerned. The counters and the target of the heart stay with the whole talk. Reactions to individual comments can appear there as context.
- Every visible post counts once. On reload, the current public state of the source applies. A missing source is marked.
- The numbers in the earlier model are invented. The [counting rules](../adr/0007-statistik.md) and the [user paths](fediverse.md) describe the planned version.

## All views

The paths belong to the extended draft including later features. The `#…` jump targets of the click model serve only navigation within the documentation.

| View and address | Visibility and primary action |
|---|---|
| **Discover** `/` · **Results** `/search/?q=…` | Public. Search, filter, open results. |
| [Public profile](index.html#profil) `/u/{account}/` | Name, home profile and released talks in a year grid with boosts, likes and comments per talk. No private statistics or drafts. |
| **Talk** `/p/{id}/` · **Version** `/p/{id}/v/{n}/` | Current or permanently cited state, table of contents, material and discussion. |
| **Slide** `/p/{id}/v/{n}/s/{k}/` · **Embed** `/embed/{id}/v/{n}/s/{k}/` | Full slide page with preview and conversation reference, or compact read-only player with backlink. |
| **Reply** `/p/{id}/c/{key}/` | Opens the right spot in the conversation together with slide and link to the original. |
| **Suggest material** `/p/{id}/suggest/` · **My suggestions** `/me/offers/` | Talk and spot pre-filled. View or take back private suggestions of the confirmed identity. |
| **Sign in** `/login/` | Address or profile link, account proof, return to the previous task. From the first upload, the return leads to one's own empty overview. |
| **My talks** `/me/` | Own account only. The same grid plus views, private draft and Manage link. In the empty state, a direct invitation to the first upload. |
| **Upload** `/me/new/` · **Preview** `/me/drafts/{draft}/` | Without an account, first zero state and sign-in. Then empty overview or two-step wizard, processing status, correction, error fixing and release. |
| **Manage** `/me/p/{id}/` | A separate management page per talk. Versions and new drafts, material, discussion, download permissions, export and withdrawal. Further options open in the respective section. |
| [Account](index.html#konto) `/me/account/` | Confirmed identity, view public profile, language, sign out and delete account. |
| **Moderation** `/moderation/` · **Individual case** `/moderation/{report}/` | Instance moderation only. Reports, decisions and blocks. |

## Who may do what?

| Activity | Guest | Confirmed identity | Speaker on own talk | Instance moderation |
|---|---|---|---|---|
| Read, share, embed | Yes | Yes | Yes | Yes |
| Reply, like, boost in own service | With own home account | Yes, where supported | Likewise | Likewise |
| Act directly in the player | Offer connection | With matching permission | With matching permission | With matching permission |
| Suggest material and withdraw offer | Confirm identity | Own suggestions | Own links and incoming requests | No special rights |
| View or change a private draft | No | Only with own talk management | Yes | No special rights |
| Manage talk data, downloads and export | No | Only with own talk management | Yes | No special rights |
| Hide someone else's comment | No | No | On own talk | On moderation decision |
| Block another person's account | No | No | No | Yes |

Server operation, backups and role assignment happen outside these views. The application checks every permission, including on direct access. A hidden menu item alone protects no data.

## Basis for checking

[OpenSpec: publication](../../openspec/changes/add-fedistage-mvp/specs/publication/spec.md) · [Player](../../openspec/changes/add-fedistage-mvp/specs/slide-player/spec.md) · [Sign-in](../../openspec/changes/add-fedistage-mvp/specs/fediverse-login/spec.md) · [Project plan](../projektplan.md)

[Conversation across service boundaries](../../openspec/changes/add-fedistage-mvp/specs/federated-conversation/spec.md) · [Material suggestions](../../openspec/changes/add-fedistage-mvp/specs/material-offers/spec.md) · [Local import](../../openspec/changes/add-fedistage-mvp/specs/document-import/spec.md)

The figures are captures of the local HTML draft in Chromium with invented data. To update them, open the respective jump target in `index.html`, capture the whole page at 1,280 × 900 or 390 × 844 CSS pixels and save it under the same name: `profil.png`, `player.png` and `meine.png` for desktop, `profil-mobil.png`, `player-mobil.png`, `meine-mobil.png`, `verwalten-mobil.png` and `vorschau-mobil.png` for the phone. Before capturing, scroll to the top so that the sticky header covers nothing. Additionally check usability at 320 CSS pixels. Real usability tests and captures of the later application are still pending.
