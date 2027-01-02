## Why

A recording of a talk is the material people look for most, yet it shows up as a bare address below the slide text.

## What Changes

- An accepted link **for the whole talk** that is a video (PeerTube, YouTube, Vimeo, media.ccc.de) gets a preview picture and title.
- The material card then moves to the top of the side column.
- The video starts on the page on demand, or opens on its platform.

Non-goals: videos offered for a single slide, uploading or storing videos, other platforms.

## Impact

`apps/talks/videos.py` (new), the worker, the player template and script, one new picture route. No migration, no new dependency.
The server asks the platform once per video; the player page may frame exactly the platforms of its videos.
