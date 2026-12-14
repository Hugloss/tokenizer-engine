# EXP045 — Exact cross-document vocabulary intersection reuse

**Frozen before candidate implementation, timing or original receipt review.**
Base `main` `439f313b9d2ef31b76c369b25f6d82505df84050`. This is independent of ongoing
EXP043 codec-routing and EXP044 exact-rank work. No original WSD006
source, historical EXP032/036/037/038/042 receipt or default API changes.

## Source and public contract

EXP042 makes `CompactMentionEvidence` avoid per-mention full-token
tuples. But `compare_compact_contexts(a,b)` still computes
`len(a.source.vocabulary & b.source.vocabulary)` from scratch
**for every cross-document pair**, even for thousands of mentions
drawn from the same two immutable document-level sources.

Introduce a separate opt-in
`tokenizer_engine.compact_source_pair.CompiledCompactSourcePair`,
created by `compile_compact_source_pair(source_left, source_right)`.
Expose both exact original source instances and the **public,
immutable shared vocabulary `frozenset`** (not hidden cache evidence),
and `.compare(left_mention, right_mention)`.

- The compiler computes source vocabulary intersection **once**.
- `.compare` retains strict source-object identity. It may accept
  either source orientation, but must reject a foreign or merely
  SHA-matching source instance. All comparisons use the original
  exact Unicode/UTF-8 annotations and derive the nine original
  WSD006 `ContextPairFeatures` fields unchanged.
- The mathematical whole-Jaccard comes from the source-common
  cardinality with inclusion/exclusion of `missing_full_types`:
  `|A∩B| - |Ma∩B| - |Mb∩A| + |Ma∩Mb|`. Source-level membership
  sets are never reconstructed from source word tuples in compare.
- The existing EXP042 `compare_compact_contexts` stays public and
  unchanged in observable behavior. To avoid two independent copies
  of all nine feature calculations, factor the existing construction
  into one small private helper accepting an already computed exact
  whole-Jaccard value. This is an implementation refactor, not a
  change in API defaults, numerical meaning or original WSD source.
- No global cache, normalization, private data, model training,
  network downloads or automatic choice of pair compiler.

## Prespecified fictional correctness fixture

Make two independent, already parsed original documents, each
768 deterministic clauses with distinct `uniktA0000..0767` /
`uniktB0000..0767` tokens and shared
`gemensam0000..0767` tokens, with Swedish-accented repeated words,
the focus `bilade`, an emoji and independently different local
word order. Every source has **nontrivial overlap** and many unique
non-overlapping lexical types.

Select **128** exact mentions per document: 64 repeated `bilade`
at stride 12, 64 unique `uniktA`/`uniktB` at stride 12;
256 fixed pair indices `(i%128, (17i+11)%128)`. Exact full-vector
parity includes **both directions**: **512 nine-element vectors**
per seed, equal to BOTH `compare_prepared_contexts` and the
public unoptimized `compare_compact_contexts`. Casefold, original
bytes, empty vocabularies, partial/multiword focus, distinct source
instances with identical text, foreign source rejection, reversed
pair direction and high/nonzero missing-type counts are separate
unit controls.

No source word scans during `.compare`, and the compiled source-pair
snapshot must be frozen with a public immutable shared vocabulary.
A requested full historical `PreparedMentionContext` remains
an explicitly expensive operation, never implicit in this API.

## Frozen three-arm performance protocol

- Python 3.11, **exactly two pinned allowed CPU cores** using
  `sched_setaffinity`. Independent original GitHub jobs for
  `PYTHONHASHSEED=0` and `123`, no hardware comparisons across jobs.
- Nine alternating baseline/candidate timing pairs per workload/seed;
  three untimed warm-ups; GC disabled only during timed calls;
  `time.perf_counter_ns()`, all original observations retained:
  2 seeds × 3 scenarios × 2 arms × 9 = **108 original timings**.
- Both arms start with the **same complete, already prepared** EXP042
  source and compact mention snapshots. Do not mix in document
  parsing, EXP037/042 compilation or full-token copying: this study
  isolates equal-work cross-document comparison reuse.
- `warm_four`: 256 original cross-document pair IDs × four consumers;
  precompiled source-pair snapshot outside timing for candidate.
- `cold_four`: same 1,024 pair comparisons, but candidate additionally
  builds the exact shared-source intersection **once per timed round**.
  This is the **primary gate: baseline/candidate >1.05× in both seeds**.
- `cold_one`: one pair comparison, candidate first compiles the source
  intersection. Record any single-use regression and never enable
  the new API automatically.
- Each arm checks a stable checksum based on **all nine** numerical
  features, not only the whole-Jaccard. Exact 512 reference equalities
  and original source SHA256/fixture hashes are recorded before timing.
- Independent auditor with source/fixture pins, full raw paired timing
  validation, original negative controls and deliberate corruption
  tests is required. All interrupted and failed original executions
  must remain visible; no best-of-seed filtering.
- A successful gate qualifies only explicit *same-two-sources reused
  across many comparisons*. Do not modify the EXP042 default method,
  infer lower peak memory, or claim end-to-end tokenizer inference gains.
  Remove temporary benchmark workflow before merging.

## Research boundaries

Synthetic source comparison performance, not improved word-sense
prediction, morphological segmentation, pretrained tokenizer efficiency,
causal language-model loss, real Swedish generalization, or vLLM
throughput. Preserve exact original receipts of older EXP042/038
negative experiments and distinguish component latencies.
