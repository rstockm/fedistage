## Decisions

- Affordance: the foot of the card (slide count and arrow) instead of buttons on the image, opening an inline "expanding preview grid" (Google Images, Codrops). Sheet edges below the card were tried and removed as visual clutter.
- The pile is an ordinary link to `p/<id>/v/<n>/folien/`; without script it opens a standalone page, with script the same address delivers a fragment (as for the conversation).
- Movement with the Web Animations API (CSP stays unchanged); `prefers-reduced-motion` switches it off.
- One carpet at a time.
- Thumbnails are cached next to the slide images; withdrawn talks answer 410 as for images.
