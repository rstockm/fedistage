## Decisions

- Overlay, not a pushed-down area: stage and controls fill the window, so an area below would need
  scrolling again or shrink the slide. The panel has the shape of the account menu (`details`,
  scrim, tab) and sits inside the stage, so it is there in full screen too.
- Phones: a sheet from the edge.
- One template for card and panel. Paging replaces both from the slide's own page.
- QR codes are drawn by the server (`qr.svg`, `qr.png` under the slide address) with the same
  access rule as the slide. No external service.
- The large code uses the native `popover`.
