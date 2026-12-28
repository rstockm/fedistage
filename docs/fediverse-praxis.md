# What FediStage can adopt from existing services

**As checked on 20 December 2026.** The [stories about the talk](ux/fediverse.md) are the goal. Public responses over HTTPS, project sources and documentation were checked. There was no login, no write access and no test posting. The services named are role models; another installation needs none of them as a central intermediary.

## The shortest experiment

First we check whether the speaker's home server already provides everything for the [shared conversation](adr/0010-gespraech.md). One main post, one slide image and two approved home servers are enough for that. The following methods are documented; how they work together with FediStage still has to be shown.

| Step | What the existing service takes on |
|---|---|
| Announce and show a slide | [Create a status](https://docs.joinmastodon.org/methods/statuses/#create). For the chosen slide, [upload an image with description](https://docs.joinmastodon.org/methods/media/#v2) and place it below the main post via `media_ids` and `in_reply_to_id`. |
| Read in the player | Fetch the main post and [public context](https://docs.joinmastodon.org/methods/statuses/#context) from its origin server. `descendants` provides replies. [`in_reply_to_id`, `uri`, `url`, `favourites_count` and `reblogs_count`](https://docs.joinmastodon.org/entities/Status/) yield indentation, identity, original and known reactions. |
| Reply in the player | [Resolve](https://docs.joinmastodon.org/methods/search/#v2) the URI of the post being replied to on one's own home server, use the local ID of the direct predecessor there and deliberately send publicly. |

**The decisive test:** After refreshing, are Sam's question, Lea's reply, Sam's follow-up and Jo's reply visible with the correct parents? Do the reactions to the talk and the comments match the test posts? The demonstration has to show that. [Test protocol and script](proben/gespraech.md) document the first real run: the thread was complete, one like on a remote comment was missing on the origin server.

**Limit:** For the public context without a token, Mastodon documents up to 60 descendant posts with a maximum of 20 levels. Since 4.5, the request itself can trigger fetching of missing replies. What the server never received can still be missing. For the MVP we do without a second synchronisation service.

## 1. Cards: The slide page can do the job itself

**Finding:** As a static application, the [FediWings client](https://github.com/rstockm/fediwings) cannot deliver an individual HTML response for a shared browser state. The separate Card Service therefore stores a public snapshot and renders its own page plus PNG. In the local sister project `fediwings-card-service`, `templates/cards/snapshot.html`, `apps/cards/render.py` and `apps/cards/views.py` are particularly instructive.

| Public trial | Result when fetched |
|---|---|
| [Card A](https://cards.wolkenbar.de/s/R3utEX2K/) and [Card B](https://cards.wolkenbar.de/s/VylFDjL1/) | Both `200`. Server HTML with `canonical` = `og:url` = requested address, `og:type=article`, title, description, absolute image URL, type, dimensions and alt text as well as `twitter:card=summary_large_image`. |
| [PNG A](https://cards.wolkenbar.de/s/R3utEX2K/card.png) and [PNG B](https://cards.wolkenbar.de/s/VylFDjL1/card.png) | Each `200 image/png`, actually 1,200 × 630 pixels, different content (544,921 and 415,435 bytes). `Cache-Control: public, max-age=31536000, immutable`. |
| Two shared links in existing public posts: [climatejustice.global](https://climatejustice.global/api/v1/statuses/117257991684372422) and [chaos.social](https://chaos.social/api/v1/statuses/117258033986475430) | Both status responses contained a `card` of type `link` with matching target address, title, description, image description and dimensions 662 × 348. For both, `card.image` was `null` at the time of checking, although the [first](https://cards.wolkenbar.de/s/GV346cDW/card.png) and [second](https://cards.wolkenbar.de/s/p1QRCJT2/card.png) source files could be fetched with `200`. |

The API proves that the cards are recognised. Whether the image was visible at publication or later disappeared from a cache cannot be determined from this. The check can be repeated read-only: read the HTML source without scripts and cookies, fetch `og:image` separately and check the image format. For the two status URLs, look at the fields `card.url`, `card.image`, `card.image_description` and `media_attachments` separately. Results may change.

### Transfer to FediStage

1. **One URL for people and preview.** `https://fedistage.wolkenbar.de/p/{id}/v/1/s/17/` delivers the player and the metadata directly in the HTML. No additional share page, no short link, no fragment as slide identifier. Images are already created during private processing. Release and visibility checks happen at FediStage. This way no draft goes to Cards.
2. **Show the whole slide.** A separate PNG at `…/s/17/card.png`, fitted into 1,200 × 630 without distortion. Position and talk in title and alt text, calibration with portrait, 4:3 and 16:9. No changing counters on the image. Preferably exactly one visible slide link in the post. With consent and a valid handle, [`fediverse:creator`](https://docs.joinmastodon.org/user/profile/) can lead to the person; Mastodon also requires the publication domain to be approved in the profile for this.
3. **Two ways to the image.** A copied link offers [Open Graph](https://docs.joinmastodon.org/entities/PreviewCard/). With **Post as image**, Lea attaches the rendered slide with alt text directly to the reply to her talk. The permanent link stays in the text. For media or quotes, [Mastodon's card service, as of 4.7.3](https://github.com/mastodon/mastodon/blob/v4.7.3/app/services/fetch_link_card_service.rb) skips the automatic preview. [FEP-8967](https://fediverse.codeberg.page/fep/fep/8967/) can mark the intended target for pure link posts, as far as the sending service supports it.
4. **Enable withdrawal.** Unlike the one-year cache of the FediWings images, ours are revalidated before reuse. On withdrawal, `410` instead of `304` even with an old ETag, for drafts seen by others `404`. Current public slides may be indexed. A new version gets new card URLs. Remote copies, caches and the display in each client remain outside our control.

**Trial:** Check two adjacent slides without JavaScript. Then open the link and the image post in the test client. Do the picture, image description and target still match after the correction?

## 2. Role models and possible extensions

For the MVP we use OAuth and the API methods named above. One-time codes, profile markers and additional dialogues are possible later answers to proven hurdles.

| Role model and evidence | What we want to use | Limit |
|---|---|---|
| [FediDB: sign-in](https://fedidb.com/platform/privacy) and [one-time code](https://fedidb.com/blog/2026/theres-a-bot-for-that) | One field, confirmation with the known service, as a fallback a code by direct message before a public profile marker. | Delivery, filters and public profile fields differ. Direct messages are not an end-to-end protected channel. |
| [FediTap](https://github.com/kasparsd/fedi-tap) and [Mastowall](https://github.com/rstockm/mastowall) | Connect once to one's own instance and then act where you are. FediTap keeps the target through authorisation. The player already knows it. | No third-party stopover and no long-lived write token in the browser. |
| [WebFinger](https://www.rfc-editor.org/rfc/rfc7033), [Mastodon OAuth](https://docs.joinmastodon.org/spec/oauth/), [Scopes](https://docs.joinmastodon.org/api/oauth-scopes/) | Determine capabilities and the responsible origin. `profile` for identity; rights for a specific action only on explicit request. | The existing session on a remote service is invisible to FediStage. Authorisation is a decision of the person and their home server. |
| [FEP-3b86: Activity Intents](https://fediverse.codeberg.page/fep/fep/3b86/) and [actual Mastodon announcement](https://github.com/mastodon/mastodon/blob/v4.7.3/app/serializers/webfinger_serializer.rb) | An offered `Like`, `Announce` or `Create` with `inReplyTo` can open the matching dialogue. `Object` opens the desired post on one's own server. | Draft. In the checked WebFinger code, Mastodon 4.7.3 offers `Object` and `Create` with `content`. A pre-filled text is not a reply, an opened dialogue is not a confirmation. |
| [FediDB blog](https://fedidb.com/blog/2026/this-blog-is-on-the-fediverse) and [WordPress ActivityPub](https://github.com/Automattic/wordpress-activitypub) | Replies from other apps as posts directly on the content. FediDB links parent posts and queries the response to remote comments at their origin. | An instance can miss replies. When fetching more, check visibility and moderation again. |
| [FEP-7888: context](https://fediverse.codeberg.page/fep/fep/7888/) and [Mastodon 4.5](https://github.com/mastodon/mastodon/releases/tag/v4.5.0) | Offer the conversation as a retrievable collection. Use `replies` and available collections to fill in missing replies. | `context` alone confirms neither membership nor completeness. Check `inReplyTo` and origin. |
| [PeerTube: timestamps](https://docs.joinpeertube.org/api/embed-player) and [ActivityPub](https://docs.joinpeertube.org/api/activitypub) | Take over the already shared link including start time. Only link, no own video hosting. | Actually play the watch link on the checked versions; seeking and embedding are different capabilities. Distinguish person and video channel. |

### Test targets for further services

| System | What is tried first | To be shown separately |
|---|---|---|
| Mastodon | Profile proof via OAuth with PKCE; action with its own authorisation; `Object` as a fallback. | Resolution of the talk and a nested reply, like/undo, boost/undo, public reply tree, both image paths. |
| [Friendica](https://github.com/friendica/friendica/blob/2026.05-1/doc/en/spec/api/mastodon.md) | Check compatible endpoints per instance. | Secure sign-in, scope of permissions, direct action, reply to a Mastodon post and the way back. |
| [Pixelfed](https://github.com/pixelfed/pixelfed/blob/dev/routes/api.php) | Check capabilities per server; test a public photo post as a suggestion. | Sign-in, text reply without own image, favourite and visibility change of a photo, each separately. |
| [PeerTube](https://docs.joinpeertube.org/api/rest-getting-started) | Personal account and its profile proof; existing recording with time link. The documented password route is ruled out. | Sign-in path without a third-party password, return to the draft, start position. Assume no general write or direct message function. |
| Other service | Resolved capabilities instead of a list of permitted brands. | Offer only the paths that actually work. Unknown or blocked targets produce no fictitious success. |

**Still open:** For MVP acceptance, one supported direct sign-in path and the complete example conversation across two independently operated servers are enough. The other rows show test targets for later compatibility promises. A publicly linkable video or photo says nothing yet about signing in with the service concerned.
