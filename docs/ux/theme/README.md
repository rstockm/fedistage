# Theme draft “Graphite”

Mockup with invented data. Adopted into the app with grain and amber; the [style guide](../../styleguide.md) is binding. As of 26 December 2026.

```sh
python3 build.py                                   # regenerate pages
python3 -m http.server 8777 --bind 127.0.0.1       # then http://localhost:8777/player.html
```

## Principle

| Level | Colour | Use |
|---|---|---|
| recessed | `#08080a` | header bar, slide stage, input fields, image post |
| base | `#17181b` | page background with fine texture |
| raised | `#202125` | cards, with light top edge |
| controls | `#2a2b30` / `#ececee` | buttons; the primary action is light |

A single accent, used sparingly. The texture lies only on the background. “Grain” is a separate SVG file and thus fits the existing CSP (`img-src 'self'`).

## New compared with the app (needs small template changes)

Shared black stage for slide and paging, progress line, initials in the conversation, calmer meta line.

## Orientation

Research by two subagents; the values were not checked individually against the sources and served only as a direction:
[Radix Colors](https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale), [Vercel Geist](https://vercel.com/geist/colors), [Material 3](https://m3.material.io/styles/color/roles), [Elevation in dark mode](https://seangeng.com/writing/dark-mode-elevation).
