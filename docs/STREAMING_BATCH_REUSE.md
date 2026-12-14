# EXP033 — Caller-owned streaming evidence across repeated exact words

The EXP031 `prepare_streaming_compound()` helper avoids repeated work
**within one word**. A batch that calls it independently for repeated word
surfaces still performs a full lexical source traversal and dynamic-programming
ranking for every occurrence.

`prepare_streaming_batch()` is an explicit opt-in standard-library adapter
for a caller that owns a repeated-word batch. It consumes the supplied iterable
**exactly once**, computes complete EXP031 evidence once per distinct exact
surface, then retains immutable references to the original occurrences.

~~~python
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.streaming_batch import prepare_streaming_batch

splitter = StreamingCompoundTokenizer({"skog": 20, "väg": 15})
batch = prepare_streaming_batch(
    splitter, iter(("skogväg", "skogväg", "nonsens"))
)

assert batch.occurrence_count == 3
assert batch.unique_count == 2
assert batch.reused_occurrence_count == 1
assert batch.at(0) is batch.at(1)
assert batch.at(0).snapshot == batch.for_word("skogväg").snapshot

# Each accessor reuses the already-derived conservative decision.
safe = batch.at(0).decision_top_k(3)
full = batch.at(1).analysis_top_k(16)
~~~

`words` and `occurrence_indices` preserve input order exactly.
`unique_words` and `unique_prepared` are sorted/aligned tuples for
O(log distinct-word-count) exact-surface lookup. No global mutable cache,
database, cross-instance state, locale normalization, opportunistic
lowercasing, or hidden second source traversal is introduced.

The adapter is a **cold one-shot compiler**: its cost must include
deduplication and initial lexical analysis. It may be slower than independent
preparation when every input is unique, and may increase memory use when
retaining large batches. Single-word consumers should continue using
`prepare_streaming_compound()` directly. Invalid words fail through the
original full-width/UTF-8 validation. Nested evidence remains pickle
compatible. A batch does not authenticate externally forged lexical evidence.

The exact-source, two-CPU cold-batch component benchmark measured
**3.075× sparse, 3.944× dense, 2.980× Unicode and 2.514× unknown** gains
for fourfold repeated exact strings, with **408 exact public equalities**.
The all-unique cold negative control regressed to **0.953×**.
[EXP033 protocol](../experiments/streaming_batch_reuse/PROTOCOL_033.md),
[original raw receipt](../experiments/streaming_batch_reuse/receipt_033.json),
[complete results](../experiments/streaming_batch_reuse/RESULTS_033.md),
[component ledger](COMPONENT_BENCHMARK_EXP033.md) and
[independent auditor](../experiments/streaming_batch_reuse/audit.py)
retain both successes and the cold negative control. Do not infer language-model tokenization improvements,
real Swedish morphological accuracy, WSD, or production performance from
repeated-word synthetic component work.

## Cold repetition crossover (EXP035)

A source-pinned, independently auditable second study measures original
synthetic sparse/dense cohorts at repeat factors 1/2/3/4/8 and a weak-repeat
negative control. The first repeat factor above 1.05× for **both** authored
cohorts was 2; 1× sparse regressed to 0.952×, and 16 distinct words with
just one additional duplicate measured 1.029×. The exact-source receipt
retains 154 original individual timings and 718 public equality comparisons.

This is *not* an automatic dispatcher. Keep using the explicit prepared
batch only when the caller's own source actually contains enough repeated
exact strings and the one-call preparation cost is justified. Untimed
`tracemalloc` Python allocation numbers are reported separately and are
not proof of lower RSS.
[Full EXP035 crossover and limitations](../experiments/batch_crossover/RESULTS_035.md).
