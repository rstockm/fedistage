# Design

Architecture decision: [ADR-0018](../../../docs/adr/0018-posts-under-talk-hashtag.md).

- Suggestions come from plain rules on the title; they only suggest, the speaker chooses.
- Hashtag posts are read anonymously from the speaker's home server and `HASHTAG_SERVERS` (three at most, one page of 40 each), cached for five minutes and never stored. Time window: from the day before the talk, without a date from the day of publication.
- Hiding is allowed to the owner and to `is_staff` (ADR-0015). Deleting a talk removes its hashtag and hidden entries with it.
- Only `public` posts; accounts that set `noindex` on an asked server are left out. A server that does not know the author's setting cannot honour it.

## Risks

- Anyone can use a hashtag and appear below a talk. Mitigation: hiding per post and account, after the fact.
- Without announcement and without `HASHTAG_SERVERS` there is no server to ask, so nothing appears.
- Mastodon's hashtag timelines need a login on some servers. Those give nothing.

## Migration and rollback

`0006_hashtags` only adds a column and a table. Rolling back removes them; the hashtags and hidden entries are lost.
