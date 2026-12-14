# EXP034 — Cold reuse crossover and allocation cost

**Frozen before benchmark:** merge base main
`6bb28df588115dbb58e9eb1bd075b762b10cfc92` (EXP033).
Study only: no modifications to original `CompoundTokenizer`, EXP030 streaming
ranker, EXP031 prepared adapter or EXP033 repeated-word batch API.

## Hypothesis

EXP033's exact-word batch compiler improves fourfold repeated authored
strings, but regresses 0.953x on all-unique data. Quantify where repeated
work amortizes the explicit deduplication/index cost. Do **not** infer a
universal batch-admission threshold from single-cohort results.

Use the same frozen original EXP033 `workloads()` fixture source, selecting
the first 16 unique sparse words and the three dense words. For each
source type, test exact repetition factors **1,2,3,4,8**, preserving all
words, original ranking and constant lexicon. Also test a weak-repeat
sparse cohort with 16 unique words and one duplicate (17 occurrences).
These are 11 fixed cold experimental cohorts; all are authored fictional
data.

## Matched timed work and negative controls

On one initialized `StreamingCompoundTokenizer`, compare:
A. independent `prepare_streaming_compound(tokenizer,word)` per occurrence;
B. `prepare_streaming_batch(tokenizer, iter(words))` plus `batch.at(i)`
for each occurrence. Both construct complete conservative snapshots, perform
the identical k=3 decision lookups, and include **all initial compilation**
work in each paired timing sample. Verify byte-exact full snapshot and k3
result equality on every case, and separately instrument exact physical
`_edges` callback counts: A=sum occurrence codepoints, B=sum unique
codepoints. Cache hit ratio cannot substitute for observed callbacks.

Use Python 3.11, **two CPU affinity cores**, PYTHONHASHSEED=0, seven
deterministically alternated A/B rounds per cohort: 154 individual timing
observations, archived unselected with cohort/source SHA256s, raw ns samples,
medians, callback counts and exact public-output comparisons. No adaptive
threshold tuning after the measurements.

A descriptive crossover point is the lowest repeat count with speedup
>=1.05x in both fixed source types; the factor-1 and weak-repeat cohorts
are negative controls and must stay in the results regardless of outcome.

## Separate untimed allocation checks

Measure Python `tracemalloc` **peak Python allocation**, not RSS or heap
size, for factor-1, factor-4 and factor-8 arms in sparse/dense cohorts;
repeat once each with GC before measurement and no tracemalloc during the
wall-clock timing experiment. Preserve both arms even if the optimization
requires more memory. Tracemalloc peak is not total process RSS, and this
is not a general production memory guarantee.

## Scope

No licensed Swedish corpus, true natural repeat distribution, classifier
or causal language-model scoring, Torch/vLLM inference, production memory
or trained tokenization model is evaluated. Keep the explicit opt-in
decision; the experiment is for honest batch-use guidance.
