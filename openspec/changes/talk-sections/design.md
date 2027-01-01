# Design

## Context

Three click models were compared on a real talk: the grip of the overview, a sticky heading with a menu, and tabs. The maintainer chose the tabs, without counts.

## Decisions

**Tabs instead of the grip.** The grip suits many equal groups. Here are five different sections: tabs show them without a gesture, and one tap is enough.

**Bound to the scroll position, not to time.** The slide has at every position exactly one size, so it follows the finger, stops with it and runs backwards by itself. Its lower edge stays on the controls below it, so it covers nothing.

**A copy flies, the stage stays.** The stage scrolls sideways and takes the swipes; changing its size would page or rebuild it. A fixed copy of the current picture and its neighbours lies exactly over it at the start, and the stage turns transparent meanwhile. Swiping moves the copy sideways with the stage. As the copy is fixed and only its transform changes, it does not tremble when the browser reports the scrolling late.

**Script instead of scroll-driven animations in CSS.** They are missing in older Safari versions, and the marking of the section needs the script anyway.

**Sharing is no section of its own:** its button is part of the controls of the slide.

**Reduced motion:** the slide scrolls away as usual and appears in the bar at once.

**Without script** there is no bar; the page is as before.

## Risks / Trade-offs

- [The bar takes 52 px] → only on phones, and only once the slide has left.
- [Large vector slides may be slow to scale] → the browser scales the finished picture (`will-change`) and draws it anew only at rest. Not yet tried on a real phone.
