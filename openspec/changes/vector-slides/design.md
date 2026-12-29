# Design

## Measured on 29 December 2026

`pdftocairo -svg` (Poppler 25.03) against today's PNG, the demo and eight real talks, 285 pages in total:

| | Result |
|---|---|
| Size per page, mean of each talk | SVG compressed 21–783 KB, PNG 62–735 KB. The SVG is smaller in eight of nine talks |
| Outliers | Largest page 4.3 MB compressed, in a talk whose SVG averages 783 KB against 298 KB as PNG |
| Extra time per page | 0.02–0.32 s |
| Content | Text is drawn as outlines, so no fonts are needed. No scripts and no references to other files in any page |

Test pages with hidden text: text beside the page, invisible text and text outside the crop box are not in the SVG. **Text covered by a shape is.**

Comparison in Chromium on about eight pages of each local real talk, 387 pages: 6 fall back to PNG, all others closely match the PNG except for one talk with a crop box (see below). The slowest page took under half a second to draw.

Not measured: Safari and Firefox, time to draw very complex pages on a phone, cropped images inside a PDF.

## Decisions

- **One SVG per slide, made from the same PDF page as the PNG**, in the same sandbox, stored compressed as `slide-NNN.svgz`.
- **Shown with `<img>`.** Browsers then run no scripts in it and load nothing from elsewhere. The address `…/image.svg` passes the same visibility check as the PNG and is sent with `Content-Encoding: gzip`, `nosniff` and the policy `sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:` for direct visits.
- **PNG for single slides** if the SVG fails or exceeds 10 MB, or 2 MB compressed. They are made after all pictures in the time that is left, so that they never make an import fail. A white background is added, because the page itself has none. The player picks whichever file exists, so no migration is needed.
- **Both show the crop box** of a page, as PDF viewers do. Until now the PNG also showed what lies outside it; pictures of existing talks stay as they are.
- **The PNG stays the reference** for cards, posts and thumbnails; Mastodon needs pixels.

Rejected: larger PNGs (more data and still blurry when zooming), pdf.js (needs JavaScript and hands out the whole PDF), and waiting for the live edition (does nothing for PDFs).

## Covered content

Covered text already appears in the reading text below the slide today. New is that covered or cropped images can be extracted from the SVG. Talks are published documents, so this is accepted without a note in the interface (decided on 29 December 2026). "Show slides as pictures only" deletes the SVG files, for example when a slide looks wrong. For existing talks the owner starts the upgrade under Manage; nothing is upgraded silently. With the owner's consent, an operator can start it for all talks of an account: `manage.py vector_slides --owner name@domain`.

A request is an empty file in `files/vector-requests/`, which the import worker works off after waiting imports. This avoids a migration. Page count and pictures are compared by number only; pictures, texts and addresses are never touched.

## Risks

- Very complex drawings can page slowly on weak devices. The size limit catches the worst; check on a phone.
- More disk space: up to about the size of the PNG files again, more for photo-heavy talks.
- Thin lines and gradients can look slightly different from the PNG.
