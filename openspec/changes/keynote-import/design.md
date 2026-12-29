# Design

## Context

Affected ADR: [0004](../../../docs/adr/0004-dokumentimport.md) (isolated document processing), amended by this change.

LibreOffice reads Keynote through libetonyek. Measured on 29 December 2026 with 32 real files (Keynote 6 to 14) and LibreOffice 26.8:

| Observation | Cause |
|---|---|
| Skipped slides are exported | the flag is ignored |
| Switched-off titles and text boxes are drawn | placeholders are always drawn |
| 4 files had far too many pages | indented slides are listed and nested |
| 3 files did not open at all | a media file name with a colon |
| Letters spaced apart | Apple's PostScript font names are unknown |
| Cropped-away parts reappear, squeezed into the frame (319 visible crops in 29 files) | the mask only sets the frame |
| Removed backgrounds and unedited originals reappear | cut-out path ignored, `originalData` preferred |

## Decisions

### Rewrite the file before the conversion

`keynote.py` rewrites the object graph: a flat list of the presented slides, no placeholder that is missing from the slide's drawables, no presenter notes, installed font families, plain media names. LibreOffice then converts the result like any presentation. After this all 32 files open with the expected number of pages.

The visibility rule errs on the private side: in doubt a title is missing from the preview, which Lea can see.

Rejected: cleaning a flat ODF export (needs a second conversion and a mapping of pages to slides). Previews embedded in the file (only thumbnails). A Mac service running Keynote (exact, but a second machine that sees private files). Publishing `.key` as an unfiltered approximation (leaks).

### Cut images for real

Every image keeps exactly one data source, the one Keynote shows. A rectangular mask is cropped and a cut-out path becomes transparency; the result is a new media file. Mirrored images, rotated masks, other mask shapes and formats Pillow does not read (for example PDF) become a grey area. In all 32 files every mask is a rectangle; 5 are rotated.

Rejected: a warning only, and rejecting files with crops (29 of 32 files).

### Run it as a script in the sandbox

It parses a foreign file, so it runs in the same sandbox with the same limits and is copied into the work directory. To cut images it needs Pillow: the sandbox may additionally read the interpreter and the installed packages of the app. That is program code; application code, data and secrets stay out of reach.

## Failure behaviour

- Missing Keynote 6 index or unknown structure: fail with the advice to upload a PDF.
- Page count differs from the number of presented slides, or zero slides: fail.
- Any other error: the usual "damaged or protected" message.

## Permissions and data flow

No new request, address or permission. The original stays private and unchanged; the rewritten copy exists only in the temporary work directory.

## Verification

Import tests with real tools in both sandboxes against a small Keynote file made with invented content (`tests/data/fixture.key`), plus damaged, old and unclear files. `make check`, `make smoke`.

## Risks

- A future Keynote version may change the structure. The unclear cases fail; a changed way of hiding content would not be noticed, so the preview stays mandatory.
- Layout can differ: cropping, line breaks, charts.
- Image fills (slide backgrounds, filled shapes and cells) are not cut: edges that Keynote trims to fit the shape appear, squeezed. Cropped and cut-out images are not affected.
- The second draft stays in "My talks" after the PDF version is published.
