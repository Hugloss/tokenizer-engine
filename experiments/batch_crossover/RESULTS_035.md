# EXP035 — Repetition crossover for cold opt-in streaming batch reuse

**Status:** source-identified synthetic component benchmark completed; isolated allocation probes also recorded. No tokenizer implementations were changed.

## Prespecified comparison and source

The [frozen protocol](PROTOCOL_035.md) was committed before the exact-checkout run. EXP035 starts from merged EXP033 `main` `6bb28df588115dbb58e9eb1bd075b762b10cfc92`, using the frozen original EXP033 fictional sparse and dense lexicons. The source-identical [benchmark run #49371240183](https://github.com/Hugloss/tokenizer-engine/actions/runs/49371240183) succeeded on **Python 3.11.18, hash seed 0, precisely two CPU-affinity cores [0,1]**. Its measured source commit was `03a841e7c0e2781228649ec728ccc74311b234f0`.

Each paired timed arm starts cold for its own call: (A) independently prepare every occurrence with `prepare_streaming_compound`, and (B) prepare the full batch with `prepare_streaming_batch` then access the prepared snapshot and k3 conservative decision for **every** original occurrence. Both retain identical full public results. All seven A/B timing pairs for each of 11 cohorts are preserved without filtering in [receipt_035.json](receipt_035.json); the [independent receipt auditor](audit.py) reconstructs medians, original Git source identities, cohort identity, source callbacks and the descriptive crossover.

**154 unselected raw nanosecond timing observations** and **718 exact full-snapshot/k3 output comparisons** were recorded.

## Complete observed cold speedup ratios

The ratio is median *independent preparation* time divided by median *explicit batch* time; >1 favors the batch. No between-cohort pooling.

| Exact repetitions | Sparse authored forms | Dense authored forms |
| --- | ---: | ---: |
| 1 occurrence | **0.952× — regression** | 1.027× — below 1.05× |
| 2 occurrences | **1.745×** | **2.062×** |
| 3 occurrences | **2.418×** | **2.978×** |
| 4 occurrences | **3.030×** | **4.021×** |
| 8 occurrences | **4.758×** | **8.210×** |

A separate **weak-repeat negative control** (16 different sparse forms and only one additional repeated occurrence) yielded **1.029×**, below 1.05×. The all-unique sparse result is an observed **4.8% regression**, not a positive outcome. Even the dense all-unique 1.027× is insufficient for the preregistered component improvement threshold.

Under these particular two fictional source families, **two occurrences per word** was the earliest tested repeat factor exceeding 1.05× for *both* families. This is a **descriptive measured crossover, not a validated global dispatch threshold**. It must not be used to claim that all real workloads with two duplicates benefit.

The original source-callback instrumentation confirms independent preparation scans every original occurrence, while batch preparation scans only each distinct exact surface. Saved callback counts in the ten fixed repetition cohorts were:

| Repetitions | Sparse saved callbacks | Dense saved callbacks |
| --- | ---: | ---: |
| 1 | 0 | 0 |
| 2 | 112 | 48 |
| 3 | 224 | 96 |
| 4 | 336 | 144 |
| 8 | 784 | 336 |

The weak-repeat cohort saved only seven callback positions. These are **observed** `_edges` callback differences, not estimates of total wall-time or underlying character comparisons.

## Separate untimed Python allocation probes

Single `tracemalloc` probes were performed after GC **outside the timed benchmark** for 1×/4×/8× factor controls. They record peak **traced Python allocations in bytes** during each full call, not total process RSS, native allocations, retained heap, or a statistical population estimate.

| Cohort | Independent peak bytes | Batch peak bytes | Difference |
| --- | ---: | ---: | ---: |
| Sparse 1× | 51,488 | 36,480 | −15,008 |
| Sparse 4× | 168,888 | 47,032 | −121,856 |
| Sparse 8× | 327,488 | 61,376 | −266,112 |
| Dense 1× | 767,543 | 760,463 | −7,080 |
| Dense 4× | 1,157,008 | 760,463 | −396,545 |
| Dense 8× | 1,300,540 | 760,463 | −540,077 |

These are directionally useful cold component allocation observations but they do **not** show peak RSS reductions or production memory improvement. Different input distribution, codec, caching lifetime, container runtime or retained object graph could change the tradeoff.

## Engineering decision and limitations

Continue to offer **explicit caller-owned** batch preparation where repeated exact words warrant it. Keep independent/single-word preparation for unique or cold one-shot requests. Do not silently normalize words or install an implicit process-global cache; the public EXP033 API already allows callers to inspect `unique_count`, `occurrence_count` and `reused_occurrence_count`.

No real Swedish corpus or compound-boundary gold, no natural frequency-of-repetition measurement, no semantic WSD accuracy, SentencePiece latency, learned token-vocabulary change, causal language-model bits-per-byte, production vLLM throughput or peak RSS measurement is established. This result is one source-identified synthetic performance experiment, not evidence that an adaptive default is safe. Unfavorable arms remain archived.
