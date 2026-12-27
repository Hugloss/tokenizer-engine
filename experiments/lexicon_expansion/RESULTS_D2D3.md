# D2/D3 — Ingestion + selective expansion (fixture receipt)

Run 2026-12-27 under `PROTOCOL_D2D3.md`. Authored fixtures
only; no admitted external lexicon.

| Metric | Selective | Unconditional |
| --- | ---: | ---: |
| Precision | 1.000 | 0.462 |
| Recall | 1.000 | 1.000 |

Ingestion: 22 rows → 21 relations (1 duplicate removed);
conflicting kinds for a directed pair abort loudly. The
selective policy never traverses `related`, `antonym`, or
hierarchical edges and respects context/sense scope; the
unconditional baseline expands through all of them, buying
nothing in recall (both reach 1.0) while losing precision.

Fixture-scale only: real-lexicon precision/recall (SALDO,
TOK-D002) remains the gate and is unadmitted.
