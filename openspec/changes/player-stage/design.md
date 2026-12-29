## Decisions

- One scroll-snap strip of all slides: native, finger-following swipe without a library. Arrows,
  keys and scrubber jump without animation.
- Pictures load for the current slide and its neighbours.
- Reading text, share link and material are taken from the server-rendered page of the slide
  (`.side`); the conversation belongs to the talk and stays, only its form targets are rewritten.
- `history.replaceState`: paging does not fill the back button.
- The stage shape comes from the PNG header of the slide; a deck has one shape.
- Without script the arrows remain ordinary links.
