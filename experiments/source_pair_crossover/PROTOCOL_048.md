# EXP048 — When is a compiled cross-document vocabulary pair worth building?

**Research-only protocol, frozen before benchmark code and timing.**
Base `main` `075c5f5753b0cc677f58c30d1a101c0f302b967f`. EXP045's original 108 timing
observations, public source-pair API and full WSD006 features are
unchanged. This is a crossover investigation, not automatic caching.

## Research question and candidate

In EXP045, repeated comparisons across the same two immutable compact
document sources improved approximately 5.1–5.4× at **1,024 pair
comparisons**, but **one** source-pair compile plus comparison
regressed. We need a source-size/overlap-dependent **cold construction
cost crossover**, not an unqualified slogan like "always compile".
Only compare existing public implementations:
- A: direct `compare_compact_contexts(a,b)`;
- B: `compile_compact_source_pair(sourceA,sourceB)` **once**
  followed by repeated `pair.compare(a,b)`.

Both arms receive the **same already prepared source and mention
objects**, and produce identical nine-field `ContextPairFeatures`
on the same sequence of pairs. Neither source compilation nor full
document tokenization is charged to either arm; only source-**pair**
compilation is charged to B in every cold timing sample. No new
production code, cache, model, or rights-gated data is introduced.

## Three preregistered fictional source families

1. **large_overlap**: reuse EXP045's frozen authored two-source
   768-clause/128-mention fixture, 769 shared vocabulary types and
   source-specific unique words.
2. **large_disjoint**: reuse large source A, replace the independently
   authored shared lexical tag in source B with a distinct same-length
   tag; retain 768 clauses, 128 mentions per source and full original
   source ownership. The only overlap is incidental repeated words.
   Treat it as a new independent source with a new SHA256.
3. **small_overlap**: construct two separate 48-clause Unicode
   documents with 48 shared individually numbered tag words, 48
   distinct unique focus words per source and repeated `bilade`.
   Use 16 repeated-focus and 16 unique-focus mentions per source
   at stride 3, total **32** mentions per source.

Generate the same deterministic 256-pair ID sequence for each cohort:
`(i%num_mentions, (17*i+11)%num_mentions)`, selecting the first N
pairs for each requested N. All pairs remain source-bound, exact
Unicode/UTF-8 and word-sense-neutral. Where N>num_mentions, repeated
pairs remain *explicitly counted*; neither comparator caches full
feature vectors, so this is not misleading cross-pair memoization.

## Frozen schedules, correctness and acceptance

- **Nine** requested numbers of cold pair comparisons:
  **1, 2, 4, 8, 16, 32, 64, 128, 256**, fixed in this order;
  **three** source families above = 27 workloads per seed.
- Python 3.11, `PYTHONHASHSEED=0` and `123` in independent
  exact-checkout GitHub jobs; require **exactly two** pinned
  allowed CPU cores, abort if unsupported.
- Nine alternating baseline/candidate timing pairs per workload,
  three untimed warm-ups, disabled GC **only while timing**.
  Preserve **972 raw nanosecond samples**
  (2 hash seeds × 3 source families × 9 repeat counts × 9 rounds ×
  2 arms), with no outlier deletion.
- Full original vector parity checks: for each distinct selected
  pair in every cohort, compare old direct, compiled pair, and a
  WSD006 original `compare_prepared_contexts` oracle.
  Also check reversed source orientation, original Unicode/UTF-8
  byte offsets, missing-type behavior, and original source SHA256.
  At least 256 original full-vector parity cases per cohort and
  seed; no pretrained or publisher data.
- Record all raw timings, medians, baseline/candidate ratio, source
  and fixture SHA256, exact checkout/CPU/hashseed identities.
- **No default promotion** regardless of results. Report every
  ratio, including unfavorable 1- and 2-pair cold use. For each
  cohort, report the **first observed N** whose median
  baseline/candidate ratio exceeds **1.05× in BOTH original
  hash-seed jobs**. Mark the threshold descriptive and cohort-bound:
  nonmonotone/noisy later points remain visible; never infer a
  universal automatic admission policy from these data.
- Independent receipt auditor must reject modified observations,
  medians, sample counts, source hashes and missing unfavorable arms.
  Remove short temporary timing CI before merge. Run research inventory
  and EXP042/045 historical controls on the final checkout.

## Interpretation and limitations

Measured *component comparison crossover* only. No real Swedish
word-sense accuracy, compound boundaries, pretrained tokenizer
quality, causal LM loss, peak-process memory, vLLM throughput or
automatic cross-source cache lifetime is tested. Publication of a
source count or checksum does not authenticate publisher rights.
