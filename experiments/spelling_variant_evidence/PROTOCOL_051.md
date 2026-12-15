# EXP051 — Swedish spelling-variant candidate evidence

Preregistered 2026-12-15 before implementation or measurement, base main 6de23b8fabd26e67fe492b4a4475929cbdd4b61c.

## Hypothesis and contract

A reusable caller-owned vocabulary index can retrieve plausible variants without changing original bytes or mistaking spelling similarity for semantic or entity identity. Implement a task-neutral word-level index with opt-in Swedish heuristic keys, exact original and NFC/case-fold matches, explicitly reviewed aliases, and bounded deterministic candidate output. Keep original strings; no hidden correction or automatic fuzzy acceptance. Exact forms win; normalized collisions and conflicting explicit aliases abstain. Unreviewed suggestions never authorize merging. Existing byte/compound/sense APIs and historical receipts unchanged.

Swedish heuristic channels (not a phonological model): ordered conventional-style rewrites initial hv→v, fv→v, qv→kv, w→v, vowel+hr→vowel+r, dt→tt; initial hj/lj/dj/gj→j in the weak channel; ä→e in the weak channel. A stylized single interior 3→e is allowed only within a Swedish-letter token of at least five characters; identifiers and unsupported characters receive no fuzzy keys. These are candidate heuristics, not universal spelling laws. No trainable weights, word pair lookup table in package, or adaptive fitting. Exact and reviewed-alias evidence stays distinguishable from weak proposals.

## Authored public diagnostic (not independent real Swedish gold)

Freeze the vocabulary, cases and labels in fixture.py before measurement. Include user-provided Örnar/Öhrnar and W3xthuset/Vexthuset/Växthuset; held-out words constructed by the author with similar transformations, exact homophone and near-homophone collisions, ambiguous unknown queries, technical identifiers, explicit aliases and unsupported spellings. The lexical inventory is supplied to all arms and contains canonical target forms but not intended unknown variant query forms. No tuning on evaluation outputs.

Compare three policies on the identical cases: casefold+NFC exact baseline, unsafe first-candidate fuzzy selection, guarded candidate index. Count candidate hit@1/hit@3 for positive variant queries, exact identity preservation, false accepted merges on negative/ambiguous queries, unsupported-variant misses, selection coverage and correct selections versus expected trusted form. Keep row-level outcomes (including misses), report denominator for each cohort, and never describe suggestions as selected identities. Exact matches may carry weak competing candidates. Freeze a separate small explicit alias map and measure that arm as a reviewed-data control, not learned generalization. No timing/speed claims.

## Replay

Run focused local standard-library unit tests and benchmark with PYTHONHASHSEED=0 and 123, affinity two logical CPUs, no Torch, no hosted CI. Record measured source commit and SHA-256 pinning of source, fixture, runner, tests; compare deterministic JSON receipts. Disclose limited authored diagnostic, missing real source and downstream classification impact; preserve unsafe-policy and unsupported-rule outcomes.
