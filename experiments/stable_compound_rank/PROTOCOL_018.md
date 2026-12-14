# EXP018 — Stable exact-additive compound ranking and compiled candidate reuse

**Pre-implementation protocol, frozen 2026-12-14.** Base merged tokenizer-engine main: `44a57032fb61707772b46bfe57bb2af64328d8b9`. This study is independent of historical EXP008–017 and WSD001–003; the original `CompoundTokenizer.analyze` and its frozen scores/receipts must remain unchanged.

## Research question and prior negative evidence

The merged EXP016 snapshot study exhibited a capacity-sensitive ranking counterexample: with fictional lexemes `aaaaa:15`, `aaaaaa:16`, a 44-character run of `a` and `max_parts=8`, top-2 and top-16 finite-beam floating-point searches may produce different leading segmentations. An immutable snapshot fixes *consumer consistency* by choosing one full-width list, but does **not** make the original numerical ordering mathematically exact.

**H1:** If every atomic score contribution is first frozen as an **exact rational representation of its original IEEE-754 binary64 value**, accumulation is associative and comparisons are total with a deterministic path tie-breaker. Then bounded top-k DP on additive state `(end position, component count)` has the same ranked output as exhaustive full enumeration for finite tiny lattices, and all prefixes of one compiled top-16 result are mutually consistent. **Do not call this exact mathematical real-number log-likelihood:** the `math.log1p` atomic values are still binary64 approximations.

**H2:** Exposing and reusing a compiled candidate-edge lattice and a single full-width ranking avoids rescanning lexical source candidates for multiple k-consumers. A separate public result must carry original byte/codepoint offsets and exact score **units** for independent checks. This is not a new linguistic model.

**H3:** Exact integer-score ranking may be **slower** than the existing float DP for a single k; preserve regressions and report cold compilation / warm slicing separately. Do not silently replace any legacy API.

## Versioned API, mathematical contract

Implement a *new* task-neutral standard-library module `tokenizer_engine.stable_compound_rank`, exporting:
- `score_float_units(value)`: encode a finite binary64 as an integer with common dyadic denominator `2**1074` (the IEEE-754 minimum subnormal unit). This is an exact representation of each binary float **without rounding during sums**. Reject bool, NaN and infinity.
- `compile_stable_compound_rank(splitter, word, max_k=16, max_edges=50000, max_updates=1000000)`: evaluate each lexical source candidate edge **once per word**, preserve immutable inspectable start/end/lexeme/linker/edit/frequency/score-unit records, accumulate exact integer units, freeze the **full-width ranked result once**, and expose `ranked_top_k(k)` / `analysis_top_k(k)` without recomputing lexical DP. Inputs preserve original UTF-8 bytes and codepoint positions; no normalization.
- No global hidden cache, dictionary persistence, model training, `classification-engine` imports, tokenizer vocabulary insertion, raw corpus, model promotion, change to `CompoundTokenizer.analyze`/decide or historical receipt rewrite.
- Retain the same user-supplied lexical scores (`math.log1p` of weights, split/whole/linker/edit penalties). Rank all completion paths by **exact sum of the originally supplied binary64 atomic contributions**; then fewer components and a deterministic full path tuple. Preserve unknown fallback when no ranked recognized path survives its reviewed score threshold. A fallback tie is explicitly last to preserve prefix consistency, differing by design from possible legacy float tie behavior.
- Bound `max_k` at 16, `max_word_length` through the source splitter, lexical edge count and updates. Reject malformed words/lone surrogates, bool budgets and over-budget cases; no silently truncated path enumeration. Do not claim a globally optimal ranking if the search space is truncated.

## Frozen independent correctness studies

1. **Tiny exhaustive oracle:** Independently enumerate complete paths for a held-out authored `a/b` lexicon, including identical surface forms associated with distinct stems, linkers and final-e elision, compare the ranked top-k exact-score integer outputs to the independent enumerator for **at least 96 words**. The scorer must not call the new DP.
2. **Historical counterexample:** `{'aaaaa':15,'aaaaaa':16}`, 44 `a`s, `max_parts=8`; demonstrate that compiled `top_k(2)` is an exact prefix of compiled `top_k(16)` by construction, while preserving the original old-algorithm discrepancy as a separate observation if reproducible.
3. **Unicode/offsets:** `å ä ö`, emoji, NUL, linking `s`, elided final `e`, unsplit whole and empty input; exact original bytes and all prefix byte offsets.
4. **Exact score algebra:** independently verify each `score_float_units` equals its input's `fractions.Fraction.from_float` × `2**1074` exactly, including values near zero, negative penalties and finite extreme scores. Verify path sums without float addition and deterministic tie-breaks.
5. **Failure controls:** invalid Unicode scalar, unsupported splitter, zero/negative/boolean budget, oversized candidate graph, impossible updates, no-result fallback, repeated consumers, immutability and malformed source. Passing tests do **not** certify natural Swedish morphological correctness.

## Frozen timing plan (after implementation/tests)

Three independent fictional lexicons with increasing ambiguity and word lengths **6–44**, fixture seed 18018, exactly 64 words per arm, maximum parts 8 and full-width k=16. Time (a) legacy `analyze(word,k=16)`, (b) compiling a complete exact ranking, (c) slicing k=1,3,8 from one compiled object; retain nine alternating paired rounds on **exactly two CPU-affinity cores**. Crucially, if no path is recognized or the graphs exceed the budget, record the control as infeasible instead of quietly reducing it. Record every raw timing and bench identity. The comparison is **not** a fair whole-tokenizer speed test; integer exactness is a correctness objective and may cost CPU.

Freeze the full source/fixture SHA-256 and exact commit **before** timing. Preserve full receipts with negative results, code-source identity, independent numerical auditor and no heavy hosted GitHub Actions. Only claim a component speedup if actually measured with paired data. No model promotion is justified by any toy ranking score.

## Source and experiment gates

CoDeRooMor original source bytes/rights are still unqualified (data-index issue #446, data-acquisition issue #562). Existing `tokenizer_engine.compounds`, `compound_snapshot`, `compound_routing` remain the source of historical behavior; this new API is opt-in. The previous prefix-width discrepancy remains part of the evidence even if the new version is deterministic. If exact ranking cannot be shown against an independent exhaustive tiny oracle, do **not** merge a purported algorithmic fix.
