# D2/D3 — Lexicon ingestion + selective expansion precision/recall

**Frozen 2026-12-27, before measurement.** Authored fixtures
only; no admitted external lexicon (SALDO, TOK-D002, is not
admitted).

## Design

- Ingest an authored TSV lexicon through
  `tokenizer_engine.lexicon_ingestion` into a `RelationSet`.
  Traps: `related`, `antonym`, `broader`/`narrower` edges that
  must never expand; context-scoped and sense-scoped synonyms
  that expand only in scope; a duplicate row; a conflicting
  kind for the same directed pair (ingestion must abort).
- Arms: selective `expansion.expand` (context/sense given per
  query) vs the unconditional transitive baseline.
- Metrics per arm: precision and recall of returned targets
  against gold eligible targets; abstention rate on
  out-of-scope and no-evidence queries.

## Done when

Ingestion validates and reports counts; selective expansion
reaches precision 1.0 on fixtures with recall above the
unconditional baseline's precision; conflicts abort loudly.
