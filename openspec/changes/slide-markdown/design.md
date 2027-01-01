## Decisions

- **Two steps.** `apps/talks/slidetext.py` turns the extracted text into Markdown, `apps/talks/markdown.py`
  renders Markdown to HTML for slides and descriptions alike.
- **When shown, not stored.** The stored text stays as extracted (immutable, searched, used as the
  suggested image description), so existing talks improve at once and better rules need no migration.
- **Own small renderer instead of a dependency.** Only a subset is needed. It escapes everything and
  writes its own few tags, so no HTML sanitizer is needed either. Should tables or full CommonMark be
  wanted, a library such as markdown-it-py replaces `render()` alone.
- **In doubt leave it.** Only the text is known, not the layout. No word is ever dropped. A marker
  counts only with evidence: numbers need a neighbor (“2. Schritt” is a title, “1. Juni” a date),
  ordinary characters such as “-” or “§” must repeat.
- **Wrapped lines** are joined where the next word had no room in the line or the sentence clearly goes on.
- Everything on a slide is escaped for Markdown: a slide showing `**x**` shows exactly that.

## Security

Descriptions and slide texts are foreign input on public pages. Raw HTML stays visible text, links
allow only http, https and mailto, pictures become links, nesting and the reach of each pattern are limited.

## Known limits

Equal bullets on two levels stay one list, and labels of drawings remain single lines: the plain text
has no indentation. Words that `pdftotext` merged at a hyphen stay merged.

## Verification

Synthetic cases in `tests/test_markdown.py` modelled on five published talks (176 slides); those were
also run as a whole to check that no word is lost.
