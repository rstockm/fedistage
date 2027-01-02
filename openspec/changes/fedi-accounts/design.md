## Decisions

- **Names come from the hourly snapshot** ([ADR-0019](../../../docs/adr/0019-interaction-snapshot.md)):
  the same lookup that finds the picture also returns display name and profile address. No migration,
  no further request. Services without this lookup: the name from signing in (`User.first_name`),
  for co-speakers the name on the talk.
- **On a talk the agreed name wins** over the display name of a co-speaker, because that is what the
  person agreed to ([ADR-0021](../../../docs/adr/0021-co-speakers.md)). Headings across talks use the
  display name.
- **One panel for the page**, filled from `data-` attributes, as a native `popover`. A panel per link
  would repeat on every card, and cards repeat in groups.
- **Without script** the link leads to the profile as before, which shows name and Fediverse address.
- On phones the popover covers the page, so that a tap beside the sheet only closes it.

## Risks

A display name lags up to an hour. Until the first look, or if the service gives no address, the link
is `https://<domain>/@<name>`, which some services do not know.
