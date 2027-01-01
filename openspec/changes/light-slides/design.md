# Design

## Measured on 1 January 2027

The 31 slides of a real talk (18 vector graphics, 13 pictures), as sent:

| | Whole talk | First slide |
|---|---|---|
| Before | 50.7 MB | 2.0 MB |
| After | 3.8 MB | 0.19 MB |

Drawn at 1920 × 1080, the mean difference is 0.5 to 5 of 255 levels; side by side at full size no difference was seen. Converting all 31 took 24 s on a virtual machine.

## Decisions

- **WebP at quality 92, or without loss if that is smaller.** Screenshots and flat graphics are often smallest without loss. Quality 85 would save another megabyte per talk, lossless alone only a third.
- **Masks stay exact.** Pictures with one channel decide what is visible; they are only packed without loss.
- **The size limit counts afterwards.** Slides that were too large as vector graphics may now stay vectors.
- **Limits.** Packing runs in the worker, outside the sandbox, like the decoding of the slide pictures. Pictures above 10 megapixels, and whatever exceeds 30 megapixels on one slide, stay PNG: memory and time stay bounded.
- **Embedded JPEG stays as it is,** to avoid a second loss.
- **The picture for the player is made on first request,** like the thumbnails. The PNG remains the reference for cards, posts and thumbnails.
- **Existing talks are made again from the stored file,** by the way that already exists for requests. The worker asks for it at its start; a marker file says what is done. If it fails, the earlier graphics stay. Talks shown as pictures only keep that choice. Stored files, PNG, texts and addresses are not touched.

Rejected: AVIF (slower to make, little gain at this quality), one shared background file per talk (an `<img>` may not load other files), and a smaller resolution (visible on large screens).

## Risks

- After the deployment the worker is busy for a while; new uploads go first after each talk.
- Way back: an earlier release shows the new files as well, as every current browser reads WebP. Making the old ones again is a request under Manage.
