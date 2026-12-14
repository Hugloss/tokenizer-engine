# EXP036 — Set-intersection algorithm crossover: frozen before timing

Base: `main` `0d6be44fb9ddaf52162e85816705c95348ecd49c`.
This is a distinct, synthetic-only component experiment. EXP032's
original 7-run raw evidence and source hashes are immutable.

## Question
The new opt-in EXP032 `CompiledContextSets` preserves four hashed
feature sets but counts intersections with a Python generator loop.
Test whether letting CPython perform the intersection in C, at the price
of **one newly allocated small intersection set**, improves net throughput
while still reusing the original four stored sets.

## Frozen alternatives and success criteria
A: Original `compare_prepared_contexts` (8 tuple-to-set conversions/pair).
B: Merged EXP032 `compare_compiled_contexts` (4 stored frozensets/mention,
   Python membership counting, no per-pair intersection set).
C: *Candidate only*, source-local `compare_compiled_native` using
   `len(a & b)` and the algebraic union cardinality
   `len(a)+len(b)-len(a&b)`. It reuses the four public frozensets,
   creating an ephemeral intersection result but not rebuilding sets
   from source tuples. A/B library defaults remain frozen until decision.

**Primary acceptance:** C/B warm four-consumer median latency ratio must
exceed **1.05× in both independent, predefined hash-seed jobs**.
**Secondary:** A/C build-inclusive four-consumer median ratio must exceed
**1.05× in both jobs** before proposing any public implementation change.
Exact nine-field parity and no source reread are mandatory. A strong warm
result but failing cold-inclusive criterion is not grounds for replacement.
If both qualify, a separate final-source exact-checkout validation is
required before merging an API change. Otherwise archive C as a study
without default promotion.

## Frozen fixture, controls and reproducibility
- Reuse the complete *original*, source-committed EXP032 fixture module:
  64 authored Swedish-like mention contexts, exact `bilade` span,
  256 indexed fixed pairs `(i%64, (17i+11)%64)`, four consumers.
  No publisher text, model, data download or rights-gated IDs.
- Compare all three implementations against both the existing source
  and an independent elementary Jaccard oracle for 256 forward pairs
  and 256 reverse pairs **per hash seed**. Also test empty contexts,
  Unicode, emoji, NUL, multiword spans, exact source byte offsets.
- Two independent GitHub Linux jobs, CPython 3.11, PYTHONHASHSEED **0** and
  **123**. In each, require `sched_setaffinity` to exactly two allowed
  CPUs, abort otherwise; no hardware comparison across jobs.
- Nine rotated **A/B/C triplet** timings per workload, three untimed
  warm-ups, GC disabled only during timed calls, `perf_counter_ns()`.
  Preserve all individual values (3 modes × 3 arms × 9 × 2 jobs = 162).
- Workloads: **warm** (compiled once before timing, 256 pair decisions ×
  four consumers); **build-inclusive** (both compiled methods explicitly
  compile 64 source mentions before the same 1024 comparisons);
  **one-off** (each of 256 pairs compiles both mentions afresh for B/C,
  and A uses already-prepared mentions).
- Each job must produce original feature parity, fixture fingerprint,
  three source file SHA256 IDs, raw timings, medians and A/B, A/C, B/C
  ratios. An independent auditor with deliberate receipt corruption
  tests is required. Preserve every completed negative or interrupted
  execution and record tested commit/runner versions.

## Interpretation and constraints
These are same-workload Python feature component timings, not trained
word-sense model quality, real Swedish semantics, compound segmentation,
LM compression, SentencePiece speed, or vLLM throughput. Never infer
general profitability from the single authored cohort. A cold regression
must remain visible even if warm performance improves. Avoid modifying
EXP034's independent atomic-score implementation.

## Administrative identifier amendment (before observing run outcomes)

The original pre-timing protocol was committed under EXP035, but a
concurrent independent streaming-batch study also adopted EXP035.
To prevent research ledger collisions, this context-only experiment
was renumbered **EXP036** *without changing its hypothesis, fixture,
thresholds, seed jobs or timing arms*. The original protocol commit
`33d70406c3153a7bf5c4808b1e1e52bd11c62dc4` remains in Git history;
the initial EXP035-labeled workflow was deliberately disabled and any
completed observations from it must be preserved separately, never used
selectively or relabeled as preregistered EXP036 results.
