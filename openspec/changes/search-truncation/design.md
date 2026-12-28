## Decisions

- The FTS5 index of [ADR-0002](../../../docs/adr/0002-service-app.md) stays as it is. `fts5vocab` lists its words; each search word is extended by the indexed words that contain it: `licht* OR polarlicht OR nordlichter`.
- The vocabulary table lives in the `temp` schema of the connection. It stores nothing and needs no migration. Only published talks are in the index, so no other words can surface.
- Search words are folded like the tokenizer does (lower case, no diacritics).
- At most 200 words are added per search word, shortest first. Without a limit, one-letter searches become extremely slow. Word beginnings are always complete.
- Rejected: the trigram tokenizer (finds nothing below three characters, for example “KI”; needs a migration) and `LIKE` (no ranking, no folding of umlauts).

## Risks

Each search reads the whole vocabulary, so the effort grows with the number of different words. Reconsider PostgreSQL (`tsvector`, `pg_trgm`) in a new ADR once ordinary searches regularly take more than 300 ms or write locks occur.
