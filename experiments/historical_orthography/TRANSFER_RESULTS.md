# Explicit Scandinavian transfer diagnostic

Executed forward boundary scanning and independent inverse vocabulary enumeration in JavaScript. Both agree on transferred candidate sets and protection ablations. The committed Python module and assertions were not executed.

| Configuration | Hits / 3 | Candidates | Negative inputs / 4 |
|---|---:|---:|---:|
| Isolated Danish | 0 | 0 | 0 |
| Transfer Norwegian aa→å | 3 | 4 | 1 |
| Protect gaardberg | 3 | 3 | 0 |
| Incorrectly protect gaardhus | 2 | 3 | 1 |

Positive candidates: gårdhus, hårbånd, båndmål. Negative candidate: gårdberg. Protection is exact surface matching supplied by the caller, not named-entity recognition. The correct protection list is oracle-like; the incorrect list demonstrates recall loss. No automatic language inference, temporal conditioning, neural training or independent historical corpus. All vocabulary and examples authored with evaluation knowledge. No full package regression execution. Preserve both failure modes; next evaluate ambiguous names in context and independently sourced language-specific evidence.
