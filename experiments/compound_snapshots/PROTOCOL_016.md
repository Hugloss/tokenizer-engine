# EXP016 — Stable compound-analysis snapshots and bounded top-k reuse

**Pre-implementation protocol, authored 2026-12-14.** Experimental task-neutral compound metadata, not Swedish annotation or generative language-model quality.

## Motivation / observed counterexample

`CompoundTokenizer.decide(word, top_k=k)` currently invokes `analyze(word, top_k=16)` even when downstream asks for fewer analyses. Multiple consumers commonly request k=1,3,8,16 for the same word and consequently repeat the **entire** lexical source scan + dynamic program. It is also unsafe to substitute `analyze(word, top_k=k)` for that full-width run: on a constructed 44-character repeated-'a' word with `{'aaaaa':15,'aaaaaa':16}`, `max_parts=8`, top-2 and top-16 searches can return different top-ranked tied segmentations. This can result from different per-state beam retention interacting with floating-point score comparisons. Do not silently change historical EXP008–014 ranking semantics.

## Frozen change and comparisons

Add a separate, standard-library-only `tokenizer_engine.compound_snapshot` API:
- `prepare_compound(tokenizer, word)`: invokes **exactly one** existing `tokenizer.decide(word, top_k=16)`; returns an immutable `CompoundSnapshot`, retaining original word, complete ranked lexical analyses, complete decision, default conservative resolution and bytes.
- `snapshot.analysis_top_k(k)` and `snapshot.decision_top_k(k)`: slice the **same frozen full-width ranking**, never rescanning or recomputing scores. Reject invalid k (1..16); preserve `safe`, `suggested`, `whole_word`, `competing_compound`, `reason` and `abstained`. The output is useful to EXP014 `route_decision` and independent consumers, but does not import it. Expose `word_sha256` for identity checks without storing a global cache.
- Validate `word` contains valid UTF-8 scalar values; return source object as immutable snapshot, no new hidden cache or model dependency; do not make fingerprint a rights/provenance attestation.
- Explicit non-goal: change `CompoundTokenizer.analyze`, `decide`, their floating scores, historic tests or packed receipts. This is snapshot consistency, **not** an unconditional fix to numerical exactness of existing top-k DP.

## Measurements / gates

- Actual EXP008 313-word authored synthetic fixture plus no-match/empty/Unicode and adversarial repeated-character ambiguity. Compare snapshot outputs against a single full-width decision, assert exact original bytes, all hypotheses and collision semantics.
- Compare three independently repeated `decide(word,k=1/3/8)` runs versus one `prepare_compound` and three constant-time slices on the **same words**. Nine paired interleaved timing rounds, 2 CPU-affinity cores, median; do not claim throughput on untested real corpora.
- Confirm a `CountingTokenizer` executes only one `analyze` per snapshot, then zero further lexical analyses for any slice; do not assert `analyze(word,k)` equals full-rank prefix on adversarial ties.
- Freeze source fingerprints, full stdout and negative cases; no model fits, publisher data, pretrained weights or GitHub Actions. If exact GitHub checkout is not runnable locally, label reproduced results as reconstructed-source only and leave acceptance/promotion caveat explicit.

## Next gates

Numerical score/tie stability is a separate versioned algorithm research task; real Swedish morphology source intake gated by data-index #446 / data-acquisition #562. A snapshot reduces repeated work but does not imply better segmentation F1, token fertility, semantics or causal BPB.
