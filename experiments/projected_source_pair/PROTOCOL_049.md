# EXP049 — Preproject missing lexeme types into a compiled source pair

**Frozen before candidate code, timing and original performance output.**
Base `main`: `95ad3330fad3a3d04ec798203c3015e4619b2aee`.
This is an independent opt-in exact context-feature experiment and must not
change EXP045's original pair comparator or its historical receipts.

## Motivation and mathematical identity

The existing EXP045 `CompiledCompactSourcePair.compare` already reuses
`C = A ∩ B` as a public `common_vocabulary`, but each comparison still
calculates three small intersections using per-mention missing-type sets
`M_a`, `M_b`:
`I = |C| - |M_a∩B| - |M_b∩A| + |M_a∩M_b|`.

If each mention is compared repeatedly to many mentions from the other
document, explicitly bind that mention to the unchanged **pair** and
derive its projected missing shared types ONCE:
`P_a = M_a∩C`, `P_b = M_b∩C`.
Then calculate the same exact intersection with only two small
projected sets:
`I = |C| - |P_a∪P_b|`.
The original whole-context set size still equals
`|A|-|M_a|` and `|B|-|M_b|`.

This source-pair binding must remain opt-in, public and visible.
No global cache, model, normalization, guessed source identity or
precomputed full feature vectors.

## Candidate public API and compatibility

New module `tokenizer_engine.projected_source_pair`, with
`ProjectedCompactSourcePair`,
`compile_projected_compact_source_pair(left_source,right_source)`,
`BoundCompactMention`, `.bind(mention)` and
`.compare(bound_left,bound_right)`. A projected source pair should
wrap/reuse **exactly one original EXP045 CompiledCompactSourcePair**
instead of reconstructing source vocabulary multiple times.
`BoundCompactMention` must expose the exact source-owned
`CompactMentionEvidence` plus public immutable projected
`missing_shared_types` and source-pair identity. Bind validates
original source-object identity, missing-set subset invariants, and
only then computes its projection.

The comparison uses the *same* private EXP042 nine-feature assembler,
never silently materializes full token tuples, supports reversed
source orientation and rejects unrelated pair/mention snapshots.
The existing source/indices/EXP045 original comparator remain
unchanged. A manually forged snapshot is outside any provenance
authentication promise, but do not knowingly accept an invalid
missing-type subset.

## Frozen authored comparison workloads

Use the original EXP045 two-document synthetic source pair from its
published fixture, 768 independently authored clauses per source,
full original source hashes and 769 shared vocabulary types. Both
sources have 128 original selected mentions in each scenario:

1. **unique_loss:** 64 repeated `bilade` plus 64 unique
   `uniktA...`/`uniktB...` focus words; excluded types are
   mostly *not* shared between documents.
2. **shared_loss:** 128 individual `gemensam...` focus words in each
   document at stride 6, so both sides exclude distinct original
   **shared** vocabulary types.
3. **no_loss:** 128 `bilade` focus words at stride 6; the repeated
   source word remains in context, `missing_full_types` is empty.

For each family use exactly **256 fixed cross-document pairs**
`(i%128, (17i+11)%128)`; compare both directions for **512 exact
full nine-vector checks per family and seed**, against original
`compare_prepared_contexts`, EXP042 `compare_compact_contexts`
and EXP045 `CompiledCompactSourcePair.compare`. Unicode/UTF-8
offsets and full source/fixture SHA256 must be preserved. Explicit
unit controls also cover empty vocabulary, partial/multiword focus,
NUL, diacritics, same-source pair, swapped order, different source
with matching SHA, immutable public evidence, tampered original
missing sets and tampered projected sets.

## Prespecified cost and performance controls

- Exactly **two pinned allowed CPU cores** using sched_setaffinity,
  fail if unavailable. Python3.11 standard-library-only. Independent
  hash seeds 0 and 123, no cross-seed raw-time pooling.
- Nine alternating baseline/candidate timing rounds, 3 untimed
  warm-ups, disabled GC only during timed code. Original
  `perf_counter_ns()` timing receipt with all samples and source pins.
- Three scenarios × three arms per source family:
  - **warm_256**: 256 original cross-document pair comparisons,
    both pair sources and 128+128 *bound* mentions prepared outside
    timing, candidate uses bound projected evidence; original uses
    original EXP045 source-pair comparator.
  - **cold_256**: same 256 comparisons but candidate must bind all
    **256** mention snapshots inside every timed round. The shared
    EXP045 pair source is already compiled for BOTH arms.
  - **cold_one**: one cross-document pair, candidate binds two
    mentions then compares; original compares directly. Retain all
    regressions.
- All arms return deterministic checksums of **all nine** original
  features, no additional pair output caching or corpus parsing.
  **162 original raw timing observations**:
  2 seeds × 3 source families × 3 scenarios × 2 arms × 9 rounds.
- **Primary admission gate:** candidate / original **>1.05×
  cold_256 in ALL three families and BOTH independent jobs**.
  Strong warm results do not override a cold regression.
  If not met, only the experimental candidate and negative evidence
  may be merged; do not promote as an automatic replacement.
- Require exact nine-field parity, read-only public evidence,
  independent source/fixture/timing receipt auditor with deliberate
  corruption tests, preservation of earlier EXP042/045/048 evidence,
  and no recurring hosted CI. Record all unsuccessful, interrupted
  and unfavorable cases.

## Scope limitations

Synthetic feature-component work only: no Swedish word-sense
prediction, compound segmentation accuracy, causal language-model
loss, SentencePiece model inference, peak process memory, or vLLM
throughput. No automatic source-pair cache admission or universal
reuse threshold follows.
