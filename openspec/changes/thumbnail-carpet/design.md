## Decisions

- Affordance: a physical slide pile (two sheet edges plus slide count) below the card instead of buttons on the image. Combines the stacked-card "peek" with the inline "expanding preview grid" (Google Images, Codrops).
- The pile is an ordinary link to `p/<id>/v/<n>/folien/`; without script it opens a standalone page, with script the same address delivers a fragment (as for the conversation).
- Movement with the Web Animations API (CSP stays unchanged); `prefers-reduced-motion` switches it off.
- One carpet at a time.
- Thumbnails are cached next to the slide images; withdrawn talks answer 410 as for images.
