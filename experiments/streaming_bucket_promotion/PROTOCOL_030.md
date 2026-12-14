# EXP030 — Per-state streaming promotion instead of global lexical-density admission

**Frozen before EXP030 implementation or timing.** Parent: merged `main`
`14397ab81ba98e593110d8667cfd52827dfc8ebe`. EXP028 global edge-count
selection is negative for default use; EXP027's dense ranking is faster
but slower on sparse/Unicode. Independent of ongoing EXP029 PR #46.

## Hypothesis

Use one original source trie scan per codepoint, no second lexical analysis
or global density calculation in the ordinary analyzer hot path. Each
dynamic-programming (position, component count) bucket initially uses the
exact original `append + stable sort + trim` behavior, **but skips sorting
a bucket containing only its first element** (trivial ordering). After
retaining at least eight candidates in one bucket, and only when
`top_k >= 8`, promote that bucket **once** to EXP027's sorted-key
`bisect_right` insertion, retaining stable equal-key order, exact
binary64-score arithmetic and original fallback semantics. Keys are
retained only for promoted buckets **within that analysis call**.

An all-empty outgoing graph may return the original unknown fallback
immediately after the original one-time source enumeration; this is
an exact structural shortcut, not guessed lexical context. No global
word cache, precomputed lexeme score terms, model training or second trie
scan. The original `CompoundTokenizer`, EXP027 `BoundedCompoundTokenizer`,
EXP028 `AdaptiveCompoundTokenizer` and their public signatures remain
unchanged.

## Public evidence and reusable source operations

New **opt-in** `StreamingCompoundTokenizer`, subclassing the original
tokenizer, exposes original `analyze` and inherited conservative
`decide`, plus `analyze_with_evidence`: immutable original alternatives,
source_edge_count, scanned_positions, promoted_state_count, top_k.
The ordinary `analyze` path may not compute/report source counts or
construct evidence records; the explicit inspector can do so from the
already materialized source graph without another scan.

All public result scores, linked edits, complete Unicode scalars, UTF-8 byte
offsets, unknown fallback, known-word abstention and exact codec route
compatibility must match the original. Tie logic uses exactly
`CompoundTokenizer._key`; promotion must not perturb existing order.

## Frozen baseline and synthetic input grids

Primary five original EXP026/027 workloads are imported unchanged from
`experiments/lexeme_weight_reuse/benchmark.py:scenarios()`, fixture SHA256
`7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8`.
These include sparse decisions, dense ambiguity (internally 16-beam),
Unicode, no lexical matches, and 600-lexeme cold construction.

Two additional independently authored, before-run stress controls:
- `medium_overlap_decide`: overlapping a/aa/aaa/aaaa/ab/aba/b/ba lexical
  constituents and fixed mixed 10–16-character words (five repeats); with
  `max_parts=5`, `decide(k3)` internally requests the original 16-beam.
- `shallow_sparse_analyze`: the unchanged sparse source lexicon but direct
  `analyze(top_k=1)` on its first 60 synthetic forms, repeated five times.

Both have their own canonical fixture source digest. No tuning on test text
or observed timings. Do not mix second-grid input sizes with original
EXP027 or pretend the performance numbers are directly comparable.

## Exact paired experiment

Compare the three actual **unmodified** baseline public implementations:
original `CompoundTokenizer`, frozen EXP027 `BoundedCompoundTokenizer`,
and the new `StreamingCompoundTokenizer`, all on one exact checkout.
Original/bounded Git source bytes must match pinned parent. For all unique
words in each cohort compare complete original `analyze` and `decide`
dataclass outputs at k=1,3,8,16 with both baselines; no float or tie
differences allowed. Separately audit source scan count (one _edges call
per codepoint), route/compiled route parity, unknown fallback, Unicode,
known-word abstention and evidence immutability.

Exactly **two CPU affinity cores**, Python 3.11, hashseed 0, nine
deterministically rotated original/bounded/streaming timing triplets per
workload, with fixed same-workload repetition counts: frozen dense/cold 4,
frozen other 10; medium 3; shallow sparse 10. **7 workloads ×9×3 = 189
original timing samples**; report every original raw nanosecond timing,
complete parity counts, original and candidate source hashes, fixture IDs,
cold and negative controls. First-use constructor timing separately
records whether source compilation regressed.

Main preregistered guard: dense streaming >=1.05× original,
>=0.90× speed of bounded, and sparse, Unicode, unknown, shallow
and cold scenarios each >=0.97× of original, **plus exact parity**.
Medium is a separately reported generalization control and may not be
silently omitted if unfavorable. Even on success, make the new class
**opt-in only** until real Swedish/causal LM validation.

Independent receipt auditor + mutation tests, two hash seeds, two cores,
source-only research review, complete positive and negative receipts.
Temporary hosted CI removed before merge. If the guard fails, preserve
the result and do not promote the candidate.
