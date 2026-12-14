# EXP032 — Immutable context-set reuse: preregistered protocol

**Status:** frozen before implementation, benchmark timing, and receipt inspection.
Base: `main` at `41a63b7d633f026ec01214b80daa6ed924a62552`.
No publisher data, private text, trained model, or WSD target labels are included.

## Hypothesis and public API

WSD006's existing `PreparedMentionContext` already contains complete source-derived tuples, yet `compare_prepared_contexts` rebuilds *eight* sets per pair for four Jaccard features. Add a **new opt-in**, standard-library-only `CompiledContextSets` snapshot that retains the original prepared mention plus four immutable, publicly accessible frozensets. `compile_context_sets(prepared)` computes these once; `compare_compiled_contexts(left, right)` should return exactly the existing nine-dimensional `ContextPairFeatures` result without any source scan or set construction per pair. Do not mutate historical WSD006 APIs or receipts; no global or cross-source cache.

## Frozen synthetic fixture and parity

- Authored eight left context words × eight right words = 64 distinct UTF-8 sentences, each containing the annotated focus `bilade`; include Swedish diacritics, NUL, emoji and known false-morphological signals.
- 256 deterministic indexed pairs: `(i % 64, (17*i + 11) % 64)`, `i = 0..255`. Include self-pairs, reversed pairs, empty-context and multiword controls in separate unit tests.
- Assert exact equality for the **entire** named `ContextPairFeatures` object and `vector` on all 256 pairs and each reverse direction, against both current public comparison and an independently defined set-Jaccard reference.
- Prove compiled frozensets contain exactly the unique elements of the original public tuples and do not mutate during repeated reads. Type errors and absence of global cache must be explicit.

## Performance protocol

- CPython >=3.11, restrict process affinity to exactly **two allowed CPU cores** using `os.sched_setaffinity`; abort benchmark if unsupported. `PYTHONHASHSEED=0`.
- Freeze 9 alternating AB/BA paired timing rounds per arm, `time.perf_counter_ns()`, GC disabled only during timed calls, 3 untimed warm-ups. Preserve every individual duration in a JSON receipt.
- **Warm four-consumer:** 256 fixed pairs evaluated four times, comparing `compare_prepared_contexts` vs `compare_compiled_contexts` with prebuilt data on both sides; no compilation charged in this arm.
- **Build-inclusive four-consumer:** same comparisons; candidate also builds 64 compiled snapshots at each timing round. Prepared mentions are prebuilt for both arms. This is the primary cold-plus-reuse gate, and must exceed **1.05×** before recommending opt-in reuse for this cohort.
- **One-off pair:** all 256 frozen pairs each compile two contexts and compare exactly once; baseline only compares original already-prepared mentions. This is an intentionally unfavorable control and must be retained, even if it regresses.
- For each arm report baseline/candidate median ns, baseline ÷ candidate, parity counts, and full raw rounds. No "improvement" conclusion if correctness or two-core controls fail. All outputs derived from the exact tested checkout with Python version, CPU set, source/fixture hashes and code identity.
- Do not use best-of-run selection, drop outliers, mix first-use and warm performance or compare these component timings directly against SentencePiece tokenization or LM inference. If results are noisy, retain uncertainty and negative evidence.

## Limitations and integration

This is reusable **synthetic contextual feature engineering**, not a trained word-sense disambiguator, real Swedish generalization result, exact segmentation benchmark, new causal tokenizer, or vLLM throughput measurement. Existing `compare_prepared_contexts` remains the default; consumers must explicitly opt in only after measured reuse justifies construction overhead.

All outcomes (positive, zero and negative), raw timings, tests and independent tamper-audit are retained in a separate EXP032 study; update the research ledger and component leaderboard only with qualified observations.
