# <img src="docs/fedistage.png" width="360" alt="FediStage">

**One talk, many services, one conversation.**

> "This service is meant to show for the first time how the Fediverse could work together if everyone really made an effort."

You ask about a slide on Mastodon. The speaker answers right next to the slide and points you to the matching moment on PeerTube. Someone in the audience offers photos from Pixelfed. Everyone keeps their account and control over their posts.

The talk brings these free services together. Every community should be able to run FediStage itself. Reading, searching and quoting stay possible anonymously.

**Status: MVP as a test instance at <https://fedistage.wolkenbar.de>.** No release yet.

![Player showing slide 17 of the demo talk and the conversation from the Fediverse](docs/screenshots/player-desktop.png)

## What the MVP can do

| Feature | What it enables |
|---|---|
| Existing Fediverse account | One account field, no passwords of our own. Mastodon, Pixelfed, Friendica and similar services confirm the account themselves; PeerTube, Lemmy, Misskey, Loops and others with a short-lived code in the public profile. Write access only from the first action on; signed in until you log out. |
| PDF, PPTX, ODP and Keynote | Processed in isolation, checked privately, then published. Hidden slides and notes stay out. Keynote is shown approximately; a PDF export is exact. |
| Sharp slides | Slides are vector graphics while paging, so text stays sharp at any size. Photos and backgrounds inside them are sent as compact WebP. Link cards and posts use pictures. The presenter can choose pictures only. |
| Presenting | The slide fills the window, its controls always in sight. Arrow buttons, arrow keys, a scrubber or a swipe change slides in place, without flicker. Full screen (`F`) works with presenter remotes. On a phone the slide shrinks into a bar at the top while you scroll down, beside the sections of the page (text, about, material, links, conversation), and grows back on the way up. |
| Full-text search and permalinks | Every slide has an address with an image card. “licht” also finds “Polarlicht”. Old links keep showing the same slide after a correction. |
| Search results | Matching talks or single slides, both grouped by year, person, event or tag like the overview. |
| Filters | The button in the search field opens filters by year, person, event, tag, language, conversation and material. They act at once, also together with a search word, and the address can be shared. On phones the field takes the place of the logo while you type. |
| One conversation per talk | Announce, post a slide for discussion (with a preview), reply from your own app or in the player. Every slide shows the same thread. Comments show profile pictures, likes and boosts. |
| Sharing | Every slide can be shared from the icon beside full screen or from the card below: permanent link and QR code. The code can be shown large, for example from the stage, or saved as a picture. |
| Material | Suggest a PeerTube or Pixelfed link; visible only after approval. A video of the whole talk (PeerTube, YouTube, Vimeo, media.ccc.de) is previewed on top and starts on the page or on its platform; nothing loads from there before. |
| Links | Addresses written on the slides are clickable beside the player: those of the current slide and those of the whole presentation. |
| Date and details | A talk can carry its date as day, month or only the year, plus event, description and tags. The overview follows this date, so old talks stand in their own time. |
| Giving a talk together | Add the names of your co-speakers and send each their personal link. They see the private preview and agree, with their Fediverse account or with their name only, or decline. The talk is published once nobody is missing; if someone agreed in person, you can confirm that. Linked accounts also show the talk in their profile. Everyone can remove their own name later. |
| Fediverse accounts | Everyone is shown with their Fediverse account, co-speakers too. Pointing at an account, or tapping it, shows the display name and leads to the account in the Fediverse or to all talks by this person. Grouped by person, the display name stands beside the account. |
| Delete and administer | Speakers delete their talks for good, including withdrawn ones. Operators grant an administrator role by command; administrators see all talks and can delete them. Posts in the Fediverse stay. |
| Earlier talks | An operator command imports a prepared archive, for example from Slideshare, with dates, texts and the numbers from there. |
| Grouping | The overview is grouped by year; a switch beside the heading groups by person, event or tag instead. The address keeps the choice. The heading counts the talks at first and, once a grouping has been chosen, its groups (years, people, events or tags). A tab below the chosen grouping (or a second click on it) unrolls a selection window with one capsule per shown group: name, interactions, number of talks and the first slide of the latest talk; people with their picture. A capsule jumps to its group. On a desktop, a long overview also has a small map of the list in the right margin: one mark per talk, the part in the window lit. Pointing at it opens the group names; a click on a name jumps, also back to the top, and closes them again. When a list is too long for single marks, the map becomes a strip that is brighter where more talks lie. On phones and tablets a grip appears while scrolling, at the edge where the thumb is: drag it along the edge to run through the list, move onto the names to pick one exactly, or tap it to open the names. |
| Upload | Once signed in, “My talks” has a “+” that leads straight to the upload (on phones both are in the menu under your picture, as “My talks” and “New talk”). Drop or choose the file; nothing else is asked first. While it is processed, the newest slide appears beside the progress; “Cancel” stops the import and deletes the file. |
| Easy details | A date picker that accepts a year, a month or a day, also for the start and end of events, where the end follows the start; events and tags already in use can be searched and picked. |
| Details from the file | Title, language, date, known event, description and keywords are filled into the private preview as far as the file says them. You check them there, with the slides two to a row on wide screens; slide text and image description open per slide. |
| Overview | Click a cover for the talk, or the slide pile below it to unroll thumbnails of all slides. At the right of that foot, icons show likes, boosts and comments from the Fediverse, if there are any. |
| Interface | Dark, for phone and desktop, German and English. Reading without signing in. |

## Try it

Prerequisites (Linux): `uv`, LibreOffice Impress, poppler-utils, bubblewrap with user namespaces, `prlimit`, gettext. Details in [docs/entwicklung.md](docs/entwicklung.md).

```sh
git clone https://github.com/rstockm/fedistage.git && cd fedistage
make demo   # sets everything up and loads the demo talk
make dev    # http://localhost:8000
```

Reading and searching (for example for *Polarlicht*) work right away. The full sign-in with real accounts is not yet proven, and posts from a local instance would contain links that only work on your machine. `make smoke` plays through the whole story with simulated counterparts. The demo files are in [demo/](demo/).

```sh
make check        # format, lint, Django checks, tests
make smoke        # browser run (needs Chromium)
make screenshots  # renews the images in this README
```

## The views

Designed after the ["Graphit" style guide](docs/styleguide.md). All images come from `make screenshots` (as of 28 December 2026, German interface): real app, demo talk, **invented accounts on simulated servers**.

| Home | Search | Profile |
|---|---|---|
| ![Home page with published talks](docs/screenshots/start-desktop.png) | ![Search results for Polarlicht on slide 18 of the new version](docs/screenshots/suche-desktop.png) | ![Public profile of the speaker](docs/screenshots/profil-desktop.png) |

| Sign in | Upload | Private preview |
|---|---|---|
| ![Sign-in with one Fediverse account field](docs/screenshots/anmelden-desktop.png) | ![Upload form for PDF, PPTX and ODP](docs/screenshots/hochladen-desktop.png) | ![Private preview with reading text and alt text per slide](docs/screenshots/vorschau-desktop.png) |

| My talks | Manage |
|---|---|
| ![Own talks and open material suggestions](docs/screenshots/meine-desktop.png) | ![Managing a talk: new version, announcement, withdrawal](docs/screenshots/verwalten-desktop.png) |

<details>
<summary>Mobile views</summary>

| Player | Manage | Search |
|---|---|---|
| ![Player on a phone](docs/screenshots/player-mobil.png) | ![Management on a phone](docs/screenshots/verwalten-mobil.png) | ![Search on a phone](docs/screenshots/suche-mobil.png) |

| Home | Profile | Sign in |
|---|---|---|
| ![Home page on a phone](docs/screenshots/start-mobil.png) | ![Profile on a phone](docs/screenshots/profil-mobil.png) | ![Sign-in on a phone](docs/screenshots/anmelden-mobil.png) |

| Upload | Preview | My talks |
|---|---|---|
| ![Upload on a phone](docs/screenshots/hochladen-mobil.png) | ![Private preview on a phone](docs/screenshots/vorschau-mobil.png) | ![Own talks on a phone](docs/screenshots/meine-mobil.png) |

</details>

## Correcting a published talk

Under "Manage" the presenter can correct title, subtitle, slide language, license, date, event, description, tags, hashtag and image descriptions at any time, without a new version. The slides are shown there as in the preview, with slide text and image description opening under each slide. A subtitle is optional; the upload suggests one from the first slide, and it applies to all versions. The description may be written in Markdown. Slides, slide text and links stay as published; older versions keep their title and license. A post already sent to the Fediverse does not change.

## License

Every talk is published under a license. The first upload presets CC BY-SA 4.0, later ones the license of the last upload. A frame around a small slide shows what the license consists of: name (BY), non-commercial (NC), same license (SA), no changes (ND); each side is a switch. Besides Creative Commons there is the Free Art License. Under "Manage" the license can be changed at any time; older versions keep theirs, and people who already have the slides may go on using them as before. Co-speakers see the license on their personal link before they agree to be named; a later change does not ask them again. Talks from before this feature, and imported ones, show "no license given" until their presenter chooses one.

## Events and hashtags

Administrators find all events in the administration area and can merge or delete them. A click on a hashtag opens it in the [Mastowall](https://rstockm.github.io/mastowall/). Talks of one event share a page with dates, place, website and hashtag. Everyone with a published talk there can edit it, and can take the values from Wikidata. A talk can have its own hashtag, with suggestions from its title; the announcement is prefilled with it. Public posts under that hashtag appear below the conversation, and the speaker can hide posts or accounts.

## Limits

- One sign-in method is proven (Mastodon API). A [real run across three servers](docs/proben/gespraech.md) succeeded; the consent page in the browser on real services is not yet proven. Sign-in with other services is built from their source code and documentation and tested only against simulated servers.
- Announcing, liking, boosting and replying from FediStage need the Mastodon API. Accounts at Pixelfed or confirmed by profile code can upload and manage talks.
- Your home service has a say in which replies are visible.
- Not ready for public operation: no moderation, retention periods or privacy pages, no restore test. On Cloudron the import runs with the weaker Landlock sandbox ([ADR-0004](docs/adr/0004-dokumentimport.md)).
- Swiping has not been tested on real phones yet.

## Read more

- [The demonstration and six user journeys](docs/ux/fediverse.md) · [What cards and APIs can do](docs/fediverse-praxis.md)
- [Contributing](CONTRIBUTING.md) · [Project plan](docs/projektplan.md) · [OpenSpec](openspec/changes/add-fedistage-mvp/proposal.md) · [Acceptance](specs/fedistage-mvp/SPEC.md) · [ADRs](docs/adr/)
- [Inventory](docs/sbom-system.md) · [Comparison with Cosmoslide and SlideFed](docs/vergleich-slidefed-cosmoslide.md)
- Operations (draft): [common](docs/betrieb.md) · [Linux](docs/linux.md) · [Cloudron](docs/cloudron.md)
- Early draft with sample data: [click model](docs/ux/index.html) and [views](docs/ux/README.md)

## Historical pitch material on the choice of name

[![Pitch material: on the left three slides about OneSlideBack with a slide projector, on the right three slides about FediStage with a spotlight and space station](40C3/Vorschau.jpg)](40C3/40C3-Name-Vote.pdf)

[Presentation PDF](40C3/40C3-Name-Vote.pdf) · [PowerPoint with notes](40C3/40C3-Name-Vote.pptx) · [Speaker sheet](40C3/40C3-Sprechzettel.pdf) (all in German)

The image shows the two brand ideas.

## Contributing and license

How several people and their agents work in parallel is described in [CONTRIBUTING.md](CONTRIBUTING.md). Please report security issues as described in [SECURITY.md](SECURITY.md).

Copyright © 2026 Ralf Stockmann and contributors. FediStage is licensed under the [GNU Affero General Public License 3.0 or later](LICENSE). Third-party components keep their own licenses, see the [inventory](docs/sbom-system.md). The pitch material has its own [bill of materials](40C3/Material/Folien.cdx.xml) and the [license of the font used there](40C3/Material/Liberation-OFL.txt).
