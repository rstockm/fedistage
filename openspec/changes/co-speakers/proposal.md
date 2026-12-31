# Proposal

## Why

Lea and Sam give "Licht über dem Hackspace" together with Kim, who has no Fediverse account and does not want one. Lea uploads the slides. Today only Lea is named, and nobody asks Sam and Kim whether they agree.

## What Changes

- Lea enters the names of the co-speakers in the draft or later under Manage. FediStage shows one personal link per person; Lea sends it herself.
- The link opens a private preview. The person agrees with a linked Fediverse account, agrees with the name only, or declines. No access data is shared, and no account is needed.
- Publishing waits until nobody is open or has declined. For an open person, Lea can confirm: "has agreed towards me".
- Everybody who agreed is named on card and talk page and found by the search. Linked accounts also get the talk in their profile, in the person filter and in the person groups.
- The announcement text is prefilled with the co-speakers. It is still sent only from Lea's account.
- After publication, co-speakers can remove their own name, not the talk.

Non-goals: editing together, handing over a talk, messages or mail sent by FediStage, assigning slides to persons, rights of co-speakers in the conversation, groups and filters for persons without an account.

## Capabilities

### New Capabilities

- `co-speakers`: naming further speakers of a talk, their consent, and what they can do with their link.

### Modified Capabilities

None. The main specs do not cover publication yet; the additional condition for publishing is part of `co-speakers`.

## Impact

One new table (migration), one new public page with its slide pictures, draft, manage, "My talks", card, talk page, profile, filter, groups, search index, announcement text and collected speaker pictures. No new dependency, setting or permission at the home service. Existing talks stay unchanged.
