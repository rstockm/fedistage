# Design

- **Built in the browser** from the list that is already there (`.group` and its entries). Without script there is no rail; the group strips remain.
- **Lines follow the rows of the grid**, not pixel heights: the marks show numbers, the lines show place. A resize or an opened slide carpet re-reads the rows.
- **Plain fragment links** (`#g-3`, `#top`), so the keyboard and "back" work without own history handling. One tab stop, arrow keys within.
- **Room:** closed, the rail is as wide as the page margin and covers nothing. Open, it lies over the content.
- **Prior art** looked at: Immich's timeline scrubber (proportional, thinned names), Discourse's topic timeline, the footprints scrollbar study (CHI 2009).
- **Small targets:** with very many groups a segment is smaller than 24 px. The same jumps exist full size in the selection window.
- No ADR affected, no data leaves the page. Verification: `tests/smoke.py` and screenshots with real data.
