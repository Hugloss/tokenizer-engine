# EXP030 — Streaming per-state compound ranking (explicit opt-in)

StreamingCompoundTokenizer is an experimental, standard-library-only
variant of the original compound analyzer. It preserves exact historical
analyses and conservative known-word collision decisions.

~~~python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer

lexicon = {"skog": 20, "skogs": 4, "väg": 15, "snö": 18}
ordinary = CompoundTokenizer(lexicon)  # unchanged default
streaming = StreamingCompoundTokenizer(lexicon)  # explicit opt-in
word = "skogsväg"

assert ordinary.analyze(word, top_k=16) == streaming.analyze(
    word, top_k=16
)
evidence = streaming.analyze_with_evidence(word, top_k=16)
print(evidence.source_edge_count)
print(evidence.scanned_positions)
print(evidence.promoted_state_count)
print(evidence.analyses)
~~~

## Why the implementation differs

Each input codepoint's lexical source position is scanned once. No
global lexical density pass or cross-word cache exists. The first path
in a DP bucket needs no sort. For top_k >= 4, a state bucket with
four retained competing paths is promoted once from original stable
sorting to bounded-key binary insertion. Ranking keys live only during
that word analysis, not across inputs or model instances.

The public diagnostic returns source-work evidence derived during the
same scan. It does not infer a linguistic sense, normalize Unicode or
change codepoint/UTF-8 byte offsets. The subclass also works with the
existing public route_word, prepare_compound and compile_route_depths
APIs and their ordinary decoder-exactness requirements.

## Measured limits

Two exact-source, two-CPU synthetic benchmarks preserve all **405
original individual timing samples and 7,776 public-output equalities**.
The original 8-path promotion failed the preregistered dense-relative
guard: despite a **5.013×** dense speedup against original, it was only
81.4% as fast as bounded-only ranking. The separately declared 4-path
amendment passed its follow-up guard: **5.612× dense**, **1.059× sparse**,
**1.061× Unicode**, **1.591× unknown**, **1.092× shallow** and
**1.113× new fictional overlap holdout** versus original.

See [protocol](../experiments/streaming_bucket_promotion/PROTOCOL_030.md),
[post-failure amendment](../experiments/streaming_bucket_promotion/AMENDMENT_030_02.md),
[original raw results](../experiments/streaming_bucket_promotion/RESULTS_030.md)
and [independent auditor](../experiments/streaming_bucket_promotion/audit.py).

**Do not enable by default.** This is an isolated Python lexical
component benchmark, not evidence that a trained tokenizer is better
at real Swedish, WSD, causal LM prediction or production inference.
