# Style guide “Graphite”

Binding for all views. The source of the values is `:root` in [`static/app.css`](../static/app.css); components use only these variables. If a rule changes, the CSS and this document change together.

## 1. Guiding idea

A dark hall in which the slide glows.

1. **Graphite instead of black.** The base is a very dark grey with fine grain.
2. **Depth through surfaces.** What you look at or fill in lies recessed (black). What groups content or is operated lies raised (lighter).
3. **One accent.** Amber marks links, selection and progress, not decoration.
4. **The slide is the most colourful thing on the page.** The interface stays neutral.

## 2. Surfaces

| Level | Variable | Value | Used for |
|---|---|---|---|
| −1 recessed | `--well` | `#08080a` | header bar, stage, input fields, notices, image post, avatars |
| 0 base | `--base` | `#17181b` + grain | page |
| 1 raised | `--raised` | `#202125` | cards |
| 1 gallery | `--card` | `#25262b` | gallery entries, with `--card-lift` |
| 2 controls | `--control` | `#2a2b30` | secondary buttons, hover on cards |
| 2 hover | `--control-hover` | `#34353b` | hover on secondary buttons |

- At most one card deep: **no card inside a card.** Within a card, lines (`--line`) or a recessed surface provide structure.
- The surfaces differ only slightly in brightness (about 1.1 : 1). They become recognisable through the light edge and shadow (section 4); these always belong to them.
- **Grain** (`static/grain.svg`) lies only on `body` (and on the stuck group strip, which continues the page). Never on cards, slides or fields, never animated. It is a file because the CSP blocks `data:` images.

## 3. Corners

| Variable | Value | Used for |
|---|---|---|
| `--r-s` | 8 px | images in cards and stage, small buttons in fields |
| `--r-m` | 10 px | buttons, input fields |
| `--r-l` | 12 px | notices, messages, image post (recessed blocks in cards) |
| `--r-xl` | 16 px | cards |
| `--r-stage` | 18 px | the stage and the slide carpet |
| `--r-full` | round | avatars, badges |

**Nesting:** The radius is smaller inside than outside, roughly *outer minus padding* (card 16 px, spacing 8 px, image 8 px). The cover of a gallery card has no spacing: it runs flush into the top corners and keeps the same radius below. No square elements, no pill buttons.

## 4. Edges, light and shadow

The light comes from above.

| Variable | Construction | Used for |
|---|---|---|
| `--edge` | light 1 px line inside at the top | secondary buttons |
| `--lift` | `--edge` + dark hairline outside + soft shadow lying far below | cards |
| `--card-edge`, `--card-lift` | `--edge` and `--lift`, the light line 15 % stronger | gallery cards on `--card` |
| `--sink` | inner shadow from above | input fields |
| `--stage-shadow` | hairline + large deep shadow | the stage and the slide carpet |

| Edge | Variable | Used for |
|---|---|---|
| Divider | `--line` (white 8 %) | between list entries, header and footer |
| Control edge | `--line-strong` (white 14 %) | secondary buttons, avatars |
| Raised outline | `--seam-raised` (white 18 %, opaque) | the open account menu |
| Field edge | `--line-field` `#6b6d76` | input fields: at least 3 : 1 so that they can be found |
| Marker | 2–3 px inside left, accent/green/red | notice, message, image post |

No shadows on text, no coloured glow effects, no additional shadow levels.

## 5. Colours and contrast

| Colour | Variable | on `--well` | on `--base` | on `--raised` | on `--control` |
|---|---|---|---|---|---|
| Text `#ececee` | `--ink` | 17.0 | 15.1 | 13.6 | 12.0 |
| Secondary text `#a3a5ad` | `--muted` | 8.1 | 7.2 | 6.5 | 5.8 |
| Number in the overview heading `#727479` | `--faint` | 4.1 | 3.6 | 3.3 | 2.9 (large text only, never on `--control`) |
| Accent `#e3b261` | `--accent` | 10.3 | 9.1 | 8.3 | 7.3 |
| Error `#ff9aa6` | `--danger` | 9.9 | 8.8 | 8.0 | 7.0 |
| Soft text `#c9cad0` | `--soft` | 12.2 | 10.8 | 9.8 | 8.6 |
| Success `#7fd0a8` | `--success` | 11.0 | 9.7 | 8.8 | 7.7 |
| Focus `#8ecbe8` | `--focus` | 11.3 | 10.0 | 9.1 | 8.0 |
| Field edge `#6b6d76` | `--line-field` | 3.9 | 3.4 | 3.1 | 2.7 (do not use) |

Dark on light: primary button 15.7 : 1. White on danger button 9.8 : 1.

- Text at least 4.5 : 1, controls and focus at least 3 : 1.
- No pure white for body text (only hover of the primary button and the danger button).
- Colour never as the only signal: selection additionally has `aria-pressed`/`aria-current` and a border.

## 6. Type

As in Fediwings.

| Role | Variable | Font | Use |
|---|---|---|---|
| Headings | `--font-display` | Inter Tight (self-hosted, OFL) | h1–h3, brand, titles in the gallery, avatars |
| Text | `--font-body` | Inter, Avenir, Segoe UI, Helvetica, Arial (from the device) | everything else |
| Label | `--font-mono` | SF Mono, Consolas, Liberation Mono | `.kicker`, `.badge`: uppercase, letter-spaced |

| Style | Size | Weight |
|---|---|---|
| h1 | 1.8–2.6 rem | 700, −0.02 em |
| h2 | 1.15 rem | 650 |
| Text | 1 rem, line height 1.6 | 400 |
| Grey text (`.hint`, `small`, subtitle, meta lines, slide text and description beside the conversation) | 0.8–0.9 rem, line height 1.4, paragraphs 1 em apart | 400 |
| Button | 0.9 rem | 600 |
| Label, hint, meta | 0.8–0.86 rem | 400–600, `--muted` |
| Markdown in `.reading` (slide text, description) | headings 1–1.1 em in `--soft`, lists with `--muted` markers, code on `--well` | 400, headings 650 |
| Subtitle of a talk (`.subtitle`) | 0.9 rem, below the title | 400, `--muted` |
| Kicker | 0.7 rem | 600, uppercase, +0.1 em |

No uppercase except in labels, no synthetic bold or italic.

**Phones (up to 640 px):** headings, labels and grey text are 1 px larger than above (`--up`). All running text (card paragraphs, descriptions, conversation posts, notices) is set as grey text in one size, `--read` (0.84 rem + 1 px); `--ink` is left to headings, names, table values and what is typed or operated.

## 7. Controls

**Button hierarchy**

| Class | Appearance | Rule |
|---|---|---|
| `.btn` | light, dark text | the one primary action of an area |
| `.btn.light` | raised, light text | everything else |
| `.btn.warn` | dark red | irreversible, always with confirmation beforehand |
| `[aria-pressed]`, `[aria-current]` | accent fill and border | selected state |
| `a` | accent | navigation and references |
| Title as link (`h2 > a`, `.deck`) | text colour | headings stay calm |

A `button` without a class looks like the primary action, so always choose deliberately. In meta lines, links are grey and underlined; only “Reply” carries the accent.

- Target area at least 44 × 44 px; the dense list of slide links and the tags beside the conversation keep it on touch only.
- States: hover lightens by one step, focus is a 2 px ring in `--focus` with 3 px offset. Never remove focus.
- Fields: label above, hint below, surface `--well`.
- Transitions for colours 0.18 s; movement only in the gallery (lift, pile, carpet, 0.3–0.5 s; the page rail comes in from the edge in 0.34–0.36 s and leaves in 0.2–0.3 s, ground and names as one piece). All only without `prefers-reduced-motion`.

## 8. Building blocks

| Building block | Markup | Features |
|---|---|---|
| Card | `section.card` with `h2` | level 1, `--r-xl`, `--lift` |
| Stage | `div.theater` > `figure.stage`, `nav.pager` (arrow, `p.folio`, `input.scrub`, arrow, share, full screen) | one recessed block that fits the window together with its controls; all slides side by side (`.reel`, scroll snap), so paging is a cut and swiping follows the finger. Full screen: the slide alone; the controls show only while the mouse is near the bottom edge (touch: tap the middle, shown for 2.5 s), never when paging. Phones upright: edge to edge; sideways: controls beside the slide |
| Sections of a talk | `nav.talknav` > `div.talknav-links` > `a.to-slide`, one `a` per `[data-part]`; `span.flyer`, `img.rest` | phones up to 640 px: 52 px at the top once the slide has left. The slide is bound to the scroll position, not to time: it fills what the page leaves of it until it is 30 px high in the bar; with reduced motion it only appears there. The current section in accent with a 3 px line. One word per section, no counts |
| Share panel | `details.share` > `summary.step`; `span.scrim`, `span.tab`; `div.sheet` > `h2`, `talks/_share.html` | grows up out of the share button as the account menu grows down out of the picture (tab, concave necks, `--seam-raised`, `--scrim`); also in full screen. Phones: sheet from the bottom, sideways from the right. While open, keys do not page. Card “Share this slide” below, same content: one element `div.share-box` (QR symbol, link, “Copy” as the only primary button); the symbol unfolds the code inside it, with “Save as PNG”. In the card only, last and quiet: posting the slide |
| QR code | `button.qr` > `img`, download link; `div.qr-big[popover]` | black on white with quiet zone, the only place outside the slides with pure white ground; a tap shows it as large as the window allows, another tap closes |
| Talk caption | `div.caption` > `h1`, `p.byline-talk` | below the stage, on its left edge; the `h1` is smaller here (1.15–1.5 rem), because the slide is the headline |
| Gallery | `ul.grid` > `li.talk` > `a.deck`, `a.pile` | the list entry is the card; image in 16 : 9 format, edge to edge at the top, text 16 px from the sides. Two hit areas, no button on the slide: the cover opens the talk, the pile (card foot: slide count flush left, arrow in the middle, icons with likes, boosts and comments flush right; zeros are left out) unrolls all slides; while open, every icon of the foot is upside down (ADR 0016) |
| Grouping switch | `div.heading` > `nav.segments` > `a` | recessed track top right of the heading, one link per grouping, `aria-current` in accent; the accent mark slides to the new choice and takes the tab below it along (none with reduced motion), a focus ring stays on only after keyboard use; two by two on phones. The one switch for every grouping. A second click on the chosen grouping opens the selection window |
| Selection window | `button.lasche` below the chosen grouping, `div.facets` > `ul.capsules` > `li` > `a.capsule` | tab with an arrow that unrolls a dark recessed window (`--well`, stage radius and shadow) and pushes the results down; the tab grows into it, and the tab, the chosen grouping or Escape closes it. Raised, fully rounded capsules (with a picture only as tall as it needs, 6 px around, so both curves are concentric): picture or initials (people only), name, pulse icon with the sum of interactions, number of talks, first slide of the latest talk as a small pile. Years newest first, other groups by interactions; years, people and tags in up to four columns. A capsule jumps to its group strip. The list scrolls inside (at most 420 px or 60 % of the height) and fades out while there is more. No tab without script |
| Page rail | `nav.rail` (`_rail.html`) > `a.rail-top`, `a.rail-group` > `span.rail-name`, `span.rail-cell` | desktop only (from 861 px with a mouse), grouped overview from four window heights on. A miniature of the list in the right margin: one mark (`--line-field`, in the window `--accent`) per entry, one line per row of cards. Hover or keyboard focus opens the names over the content (the marks give the number; only as wide as the longest shown name needs), on the page colour (`--base`) with grey text (`--soft` where aimed at, never white); a click jumps, and on a name it also closes the rail; “to the top” comes first. **Only when rows of marks would be closer than 3 px**, a heat strip takes their place (`div.rail-strip`): lines of 2 px in `--muted`, brighter where more entries lie, and an accent marker wider than the strip. The names beside it follow the same curve, from `--muted` at 78 % on `--base` (4.5 : 1 or more) to `--soft`. Only group names stand on the rail, never single talks. No name is ever left out or covered by the marked one. When names no longer get 18 px each, a second gear (`.geared`) shows a section of them at 24 px: it runs along with the pointer on the strip and stands still on the names, a wedge shows its part of the strip. The current group strip stays at the top of the window while scrolling (`div.stuck`, pushed out by the next one). The selection window stays for choosing with pictures |
| Page rail by touch | `div.touchrail` (`_rail.html`) > `button.touch-grip`, `nav.touch-panel` > `a.touch-top`, `div.touch-names`, `div.touch-strip` | wherever the rail in the margin is not offered. The grip (84 × 72 px to touch, 56 px wide while the names are open; 36 × 64 px of frosted glass to see) shows while the page scrolls and fades after 1.6 s. Dragged, it opens the names (44 px each, inwards; the panel is only as wide as they need, 140–320 px) and the heat strip (at the edge, so that the thumb never covers a name): at the edge the names run along, over the names they stand still, letting go jumps, beyond the names calls it off. Tapped, the names stay open to scroll and tap. It stands at the edge where the thumb scrolls (`.left` mirrors it); a finger in the middle fifth leaves it where it is, without touch it is on the right. The stuck group strip is 48 px high up to 640 px |
| View switch of a search | `nav.segments.views` before the grouping switch | “Talks / Slides”, icons up to 900 px; only while searching. The heading `div.heading.results` stays one line (title, `a.clear` to lift the search, count, switches), so the grouping switch never moves; up to 800 px the grouping takes a second line. Talk cards then show the best matching slide as cover |
| Group strip | `li.group` > `h2` + `span.kicker` | across the whole gallery: name (of a person the account, then `span.known` with the display name), hairline, `.hashtag` of an event, number of talks; every group starts a new row |
| Suggestions | `p.suggestions` > `button[data-fill]` | light buttons that put their value into a field; plain text without script |
| Posts under a hashtag | `section.collected` > `h3` + `ol.thread`, `form.hide` | below the conversation; speaker and admins get two light buttons to hide |
| Slide carpet | `li.drawer` > `div.tray` > `ol.carpet` | one recessed surface: a rim around the open card flows into the tray below its row (concave corners, straight edge in outer columns), outlined by the hairline and shadow of the stage, amber pile label; Escape or the pile closes |
| Result list | `ul.hits` > `li.card.hit` | image left, text right, below it on phones |
| Conversation | `ol.thread` > `li.post.indent-N` > `span.avatar` + `div` | indentation up to 5, avatar shows the picture with the initial as fallback, on phones too; `.image-post` recessed |
| Search in the header bar | `form.search` | one field: the magnifier (inline SVG, submits, “Search” for screen readers) inside at the start, border and focus ring around the whole, fully rounded (`--r-full`) like the account picture, while buttons keep `--r-m`; at most 24 rem, centred between brand (left) and account (right). The header is always one row; up to 800 px the account buttons show icons, up to 640 px they move into the account menu, up to 640 px the search fills the space between logo and account, and below 360 px the brand shows its mark only |
| Filter area | `a.filter-toggle` in `form.search`, `div.filters` > `div.fields` + `div.actions` | second row of the header, unfolds and moves the page down; fields act at once; amber number on the button = active filters; “Apply” only without script |
| Account in the header bar | `details.usermenu` > `summary` > `span.userpic` + `span.tip`; `span.scrim`; `div.menu` > `p.who`, `.row` (icon tile `i` + text) | round picture 44 px, otherwise initials; hover/focus shows the account. Open, the menu grows out of the picture: a tab 6 px around it (concentric) flows through a concave neck into the raised panel, outlined with `--seam-raised`, the page behind dimmed with `--scrim`. Name and account, then rows of icon and text; “Disconnect” last, below a hairline. Up to 640 px it also holds “My talks” and “New talk” (amber tile). Without sign-in `a.btn.light` “Sign in” |
| Fediverse account | `{% account acct %}` (`a.owner-link[data-person]`), one `div.person-panel[popover]` in `base.html` | the account always comes first and in full; the display name stands beside it where there is room (group strip, capsule, filter, talk caption from 861 px). Hover (250 ms) or click opens the panel at the link, built like the account menu without its tab: account, display name, “Open in the Fediverse”, “All talks by …”. A click keeps it open. Phones: sheet from the bottom, sideways from the right, page dimmed with `--scrim`. People without an account are plain text |
| Upload | `label.drop` > `svg.drop-mark`, `strong`, `span.drop-or`, `input[type=file]`, `span.drop-meta`; `p.drop-note` below | one recessed surface without a card around it, everything flush left: mark, headline in `--font-display`, one sentence, formats and limit below a hairline. The whole area takes a click or a dropped file; with script the field is only for the keyboard and the transfer starts at once. On touch devices and up to 640 px there is nothing to drag: mark as a small pile of slides, then one full-width primary button (`span.drop-pick`), all centred |
| Processing | `div.card.making` > `div.pile-view` + `div` | newest finished slide on a small pile, beside it the count in large figures and the progress bar; one column on phones |
| Date field | `input[type=text][data-date]` + `label[for]`, `{% include "talks/_pickers.html" %}` | **every date field uses the date picker**, never `type=date`; the text field is the posted value and remains without script |
| Date range | `div.range` > two `div`; `data-date-until="<id of end>"` on the start | one row, stacked up to 640 px; the end takes the date of the start unless a later end is set |
| Date, event, tags | `static/pickers.js` + `pickers.css` | date picker with year, month and day; searchable list for the event, chips for tags; the plain fields remain without script |
| Own talks in the header bar | `div.split` > `a.btn` + `a.btn.add` | only signed in: “My talks” and a “+” straight to the upload, as one button in two parts; up to 640 px both move into the account menu |
| Video in card | `ul.videos` > `li` > `a.screen` > `img` + `svg`, `div[data-about]` | only videos of the whole talk; their material card then comes first beside the conversation. 16:9, `--r-s`, title below it as grey text, play mark in `--well`/`--ink`; on demand the platform's player takes the place of the picture and stays while paging |
| List in card | `ul.links` | dividers, no sub-cards |
| Links of the slides | `ul.links.found` > `li` > `a` > `svg` + `span` | dense, without dividers; a 16 px symbol of the site in `--muted` from `static/icons/links.svg`, never fetched from the site; 44 px targets on touch |
| Date in varying precision | `fieldset.dates` > `legend`, three `div` with `label` and field | day, month (list) and year in one row; one hint and one error message for all three |
| Sign-in | `section.narrow.login` > `h1`, `div.entry`, `dl.facts`, `p.join` | no card and no kicker: one left axis, a large heading (2.4–4.5 rem) that names the action, field and button in one row, the requested rights as a table under a 2 px rule, then where to get an account |
| Invitation | `section.card.consent` > `h2`, `dl.facts`, `ul.answers` > `li` > `.btn` + `p` | one card below the title. One question, its terms as a table, then one row per answer: the button flush left, what follows from it beside it. Terms and explanations share one axis, the buttons stand at equal distances; up to 640 px the explanation goes below its button |
| Slides to look at | `section.preview` > `ol.sheets` > `li.card` > `img` + `.foot` | the slide fills the top of its card with all four corners rounded; below it one line of 48 px with the number on the left and, if the slide has text or an image description, a fold-out on the right. Two columns from 861 px |
| License picker | `{% include "talks/_license.html" %}` (`static/license.js`, `license.css`) | a small light slide with the name of the license in the middle of a recessed field; each side is a switch for one element (round knob with symbol and code) and an amber line when on. Legends lean against their side and say only what applies now. Up to 640 px no recessed field: the switches sit in the corners, and the amber line is the edge of the slide. New parts of the name are gold for about a second. Without script a plain list |
| License in the player | `{% include "talks/_license_line.html" with terms=version.terms only %}` | amber discs with the elements, then the name; below it the meaning in `small` |
| License among the facts of a talk | `span.license-mark` > `a[rel=license]` | last item of `p.byline-talk`: "Lizenz:" and the short name as a muted link, no symbols; nothing without a license |
| Notice | `p.notice`, `li.message.success/.error` | recessed with marker on the left |
| Label | `p.kicker`, `span.badge` | monospace |

## 9. Layout and spacing

- Width: header and footer always `--width-gallery` 1440 px. Content `--width` 1120 px; overview with its search results, other pages with the gallery, player and managing a talk (`.studio`) `--width-gallery`, at most four cards in a row; forms `section.narrow` 720 px (`.wide` 860 px).
- Spacing steps: 4, 8, 12, 14, 18, 24 px. 24 px between sections, 16–26 px within cards. In a long form, groups of fields are `div.part`: 24 px above and below a hairline.
- Two columns only in the player (conversation 2 : details 1), when managing a talk (details 3 : the rest 2; its slide list has three columns from 1200 px) and in the slide lists of preview and management (`ol.proof`) and invitation (`ol.sheets`), two equal columns; single column up to 860 px. In these cards the slide image runs from edge to edge.
- No horizontal scrolling from 320 px width upwards.

## 10. Building a new view

```django
{% extends "base.html" %}{% load i18n %}
{% block content %}
<section class="narrow">
  <p class="kicker">{% trans "Bereich" %}</p>
  <h1>{% trans "Titel" %}</h1>
  <div class="card">
    <h2>{% trans "Abschnitt" %}</h2>
    <label for="x">{% trans "Feld" %}</label>
    <input id="x" name="x">
    <button class="btn" type="submit">{% trans "Hauptaktion" %}</button>
  </div>
</section>
{% endblock %}
```

Checklist:

- [ ] Only existing classes and variables; justify new values here first.
- [ ] Exactly one primary action per area.
- [ ] No card inside a card.
- [ ] No `style` attributes (the CSP blocks them) and no third-party servers for fonts or images.
- [ ] Keyboard, focus, 320 px and 1440 px checked; `make check`, `make smoke`, `make screenshots`.

## Logo

The horizontal Orbit logo (`static/fedistage.svg`) pairs amber panels and “Fedi” with a white centre and “Stage”. Use it at 160 × 32 px on the dark header. From 360 to 640 px it shrinks with the screen (34 % of its width, 120–160 px) and the search gives way, with the same air on both sides; while the search has the focus, the logo slides out to the left and the field grows into its place (0.32 s); below 360 px show only the mark (`static/mark.svg`) at 32 × 32 px. Keep “FediStage” as the home link’s accessible name at all sizes.

Browser tabs and home screens show the mark on a dark tile (`--well`), so that it stays visible on light surfaces: `static/favicon.svg` and `.ico`, `static/icons/` and `static/manifest.webmanifest`. The maskable icon keeps the mark inside the central 80 % circle.
