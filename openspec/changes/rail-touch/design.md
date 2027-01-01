# Design

## Context

`setupRail` (`static/app.js`) builds rail and stuck heading only for windows from 861 px with a mouse. Places, heat strip and second gear come from the change `rail-scale` and are reused.

Mockup: [`mockup/index.html`](mockup/index.html) shows a phone in a frame, the mouse stands for the finger; [`mockup/phone.html`](mockup/phone.html) is the phone alone. Picture: [`mockup/stages.png`](mockup/stages.png), from the left: grip while scrolling, dragging at the edge, over the names, tapped; then the same three with 462 people.

## Decisions

**A grip instead of a permanent strip.** The margin of a phone is 12 px: too narrow to see or hit. The grip is 84 × 72 px to touch (caught further in than the strip, it still runs along the edge until the finger moves 16 px inwards), 36 × 64 px of frosted glass to see, and shows only while the page moves.

**The same two gears as on the desktop,** changed by the side the finger is on. The strip stands at the edge and the names inwards of it, so that the thumb never covers the name.

**One look for every length.** A phone has room for about 16 names of 44 px, so marks and the stages of the desktop would not help. If all names fit, they simply do not move.

**Groups only,** as on the desktop: no single talks beside the names (the click model still shows them).

**The page jumps on letting go,** not while dragging. Following live would load hundreds of slide pictures that nobody looks at, and moves the page before one has decided.

**Tapping as a full second way,** because dragging is not possible for everyone (WCAG 2.5.7) and is not found by everyone.

**Everything that is not the desktop rail gets the grip:** tablets and narrow windows with a mouse too. No third case.

**The edge of the thumb.** Browsers do not tell which hand holds the phone, but where the finger goes down to scroll. Left of the middle fifth puts the grip left, right of it right; in the middle it stays. Only a finger that moves up or down counts, not a tap or a sideways swipe. Plain touch events, the same on iOS and Android. A button with a remembered side came first and was dropped: the next swipe would overrule it.

**System gestures.** Android goes back on a swipe inwards from the edge. The drag starts on the grip and only counts as ours with `touch-action: none`; if the system takes over, `pointercancel` calls it off.

**Permissions, data flow, failure:** unchanged; without script there is no grip. No ADR is affected.

## Verification

Click model with simulated touch at 320, 390 and 768 px (24 and 462 groups): 48 of 48 drags at the edge and 48 of 48 onto a name reached their target. Not tried on real devices; the back gesture of Android and the bars of Safari need that.

## Risks / Trade-offs

- [The grip covers the edge of a card while scrolling] → it fades after 1.6 s and lets touches through then.
- [The gesture is not discovered] → the grip shows with every scroll, and a tap shows the names.
- [The stuck heading takes 48 px on a phone] → lower than on the desktop; no other bar is fixed there.
