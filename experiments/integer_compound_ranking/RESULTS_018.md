# EXP018 — Exact top-k for an explicitly quantized integer compound score

**Completed 2026-12-14. Opt-in experimental mathematics, not an improved trained tokenizer.** The protocol was committed *before implementation/timing* at `abca0ed8e0bb48c0fcbf4b3f11efa181eef1ea1f`, and the first paired timing harness before initial run at `5aeed83c9067cf64e6d774773bb5f8cee0dc87e1`. Five subsequent amendments were committed before the corresponding changes and tests; all initial regressions, negative results, source identities and their local receipts are preserved, not silently rewritten.

## Mathematical objective and exactness boundary

The historical `CompoundTokenizer` uses floating additions for `log1p(relative_frequency)`, split/linker/edit penalties and whole-word bonus. On a synthetic 44-character repeated-`a` input with `{'aaaaa':15,'aaaaaa':16}`, the historical first-choice segmentation **changes** across independently requested k=1,2,3,8,16, despite displayed score equality; this breaks prefix stability of top-k ranks.

The **separate** `StableCompoundRanker` defines a new objective, using Python integers:

```text
scale = 10^12
Q(frequency)  = round(scale * log1p(frequency))
Q(penalty)    = round(scale * penalty)
score(path)   = Σ Q(frequency(piece))
                - (number_of_pieces - 1) * Q(split_penalty)
                - Σ Q(linker_penalty) - Σ Q(edit_penalty)
                + Q(whole_bonus) if the path has one whole piece
```

All integer additions and rank comparisons are exact. **This is exact ranking for the newly defined quantized score only**; float `log1p` quantization may differ on near-ties or platforms, and it is not a mathematical exact summation of the unquantized transcendental logs. `ScoringProfile` exposes the precision, lexicon-derived cached gains, penalties and a SHA-256 configuration fingerprint; `CompiledCompoundLattice` publicly exposes all original lexical spans/UTF-8 offsets and costs. `LexicalEdge.integer_transition_gain` precomputes the linker/edit penalty once, rather than recalculating it per path expansion.

The partial top-k DP retains exactly k best prefixes for each fixed `(position, number_of_pieces)`, using exact integer additive score and a full deterministic lexical path tie key. All such prefixes have the same valid suffix space, so retaining top k is sufficient **for this explicit objective**. On a tie with unknown fallback, **recognized analyses win ties over fallback**; the fallback remains available as an alternative when fewer than k recognized analyses survive. This corrects an EXP018 post-review counterexample and keeps k=1 the exact prefix of k=16.

## New reusable APIs

- `StableCompoundRanker(splitter, digits=12).compile_word(word)` makes immutable, public, decoded-byte-aware lexical candidate edges in **one source scan**. `rank_compiled(lattice,top_k=k)` reuses edges, scores and penalty profile without reading the trie again.
- `ranker.prepare(word)` or `ranker.prepare_compiled(lattice)` computes the complete 16-wide integer ranking **once**, returning an immutable `IntegerCompoundSnapshot`; `.rank_top_k(k)` and `.decision_top_k(k)` are zero-DP slices. `CompoundDecision` remains compatible with existing marker-free `route_decision`.
- Old `CompoundTokenizer.analyze`, `decide`, historical scores, frozen EXP008–017 receipts, pretrained assets, and root-package import behavior are untouched.
- Admission guards: Unicode/scalar validity, word/edge/DP count limits, explicit fail on changed lexicon edges, profile mismatch, forged word hash and invalid k. This is not a cryptographic source rights certification.

## Focused correctness evidence

- The repeated 44-letter adversarial input has **>16 complete paths**. The versioned top-k result agrees with independent complete enumeration, including all score/path keys, across k=1/2/3/8/16. The historical method produces **multiple different first boundaries** across k values; both phenomena are explicitly tested.
- All **313** authored EXP008 words have **identical versioned first-choice lexical identities** to the earlier float implementation for this fixture, and all 313 have stable top-k prefixes and UTF-8 reconstructions. This does **not** imply general numerical equivalence.
- **90 additional deterministic random small lattices** match independently enumerated quantized path scores and lexical ties. Unknown-score ties (both known whole vs unknown and compound-only vs unknown) retain one deterministic top-k prefix. Known complete-word ambiguity still abstains; Unicode, NUL, emoji, edit/linker, forged/oversized inputs and public profile identity are covered.
- **10/10 focused integer-oracle tests and 5/5 ranked-snapshot tests pass locally**, 0 errors/skips. Combined with original routing/snapshot/workflow tests, `*compound*.py` found **39/39 local controls passing**, not the full repository suite.

## Measured component performance — positives and regressions preserved

All times are **median across nine paired/interleaved local runs** on exactly two CPU affinity cores `[0,1]`, Python3.13.5. Inputs are 313 small, *authored synthetic* forms and a separate crafted dense 44-character case. Ratios are local component timing, **not tokenizer/LM throughput**.

| Local completed trial | Old float median | New integer median | Interpretation |
| --- | ---: | ---: | --- |
| Initial one k=16, including compile | 8.933 ms | **13.571 ms** | **Regression (1.52× slower)** |
| Initial one k=16, lexical edges reused | 8.933 ms | **8.265 ms** | Small 1.08× component improvement |
| Precompute linker/edit costs, repeated k=1/3/8, edges reused | 23.143 ms | **20.562 ms** | 1.13× positive in that run |
| Cache lexical tie keys everywhere, repeated k=1/3/8, edges reused | 27.360 ms | 25.265 ms | 1.08× positive vs float, but A/B trial shows regression vs simpler integer |
| Automatic dense threshold, repeated k=1/3/8 | **22.421 ms** | 25.061 ms | **Regression; rejected and reverted** |
| Returned simpler strategy, repeated k=1/3/8 | **27.180 ms** | 30.839 ms | **Regression; no robust repeat ranking speedup** |

Controlled **same-session A/B** comparison of cached vs recomputed tie keys: for 313 ordinary words (1–5 lexical edges) caching was **6.8% slower** (7.469 ms vs 6.992 ms); for 150 repeats of one dense crafted 44-letter word with 79 edges, caching was **3.20× faster** (192.274 ms vs 614.611 ms). Since this is an authored edge-case-specific benefit and slows ordinary words, the cached-key strategy and automatic edge threshold were *not promoted*. Amendments [01](AMENDMENT_018_01.md), [02](AMENDMENT_018_02.md), [03](AMENDMENT_018_03.md), [04](AMENDMENT_018_04.md), [05](AMENDMENT_018_05.md) preserve chronology and each negative outcome.

### Final-source matched snapshot comparison

After the fallback-tie correction, a fresh nine-round run with source SHA pinned compared three k=1/3/8 requests per word:

| Arm | Median for 313 words | Scope |
| --- | ---: | --- |
| Historical float `decide` repeated three times | 24.206 ms | Three lexical DPs and scans |
| Existing EXP016 float snapshot once | **14.244 ms** | One scan and float DP, three slices |
| New stable integer snapshot, compile+rank once | 20.828 ms | One scan and integer DP, three slices |
| New stable integer snapshot on *precompiled* edges | 13.856 ms | Excludes lexical compilation cost |

Compared with repeated float decisions, the new integer snapshot is **1.16× faster** including compile. **But the existing float snapshot remains 1.46× faster than the new cold integer snapshot** (14.244 vs 20.828 ms), and that is the fair competing API for repeated consumers. With already-prepared lattice edges, integer snapshot times are close; this does not justify replacing the default implementation.

A final-source frozen core benchmark found old float k=16 7.143 ms vs new integer precompiled 7.158 ms, essentially tied; adding compile costs 12.869 ms, a clear regression. Three-rank repeated comparisons varied among sessions; **do not claim a robust speedup** from repeated ranking alone.

## Reproducibility and exact source boundary

New source files and focused test files have **Git blob IDs independently matched to local exact bytes**. Final module source SHA-256 `b5a42e4d5749ed554aefd5d9fd01877cde2ed197a0dd4c6998b7d9e14463e3`. Original authored fixture source SHA-256 `3eb694f4f1a9a0230986efd0181d08eb65bca6488adb2e448136aabd17822246`. The two final-source timing receipts, retained locally without overwrites:
- Final combined ranking receipt: `tokenizer_exp018_receipt_final.json` SHA-256 `970a6a9be1288f249883bae0c93c4da631b5e9b3abf4b61b2ad8e4e6fba63fcf`.
- Final snapshot receipt: `tokenizer_exp018_snapshot_receipt_final.json` SHA-256 `33462854f42cb6184f2749f94d85e9e6ae3d54a27a7d87aad9185b918a56f073`.

Earlier source-anchored local receipts (each separate, not overwritten):
1. `eebfebc07fc91a8e0be50a645c4e5552da44ff75b5750ae2b392198a193016dc`
2. `a60cbf31e5891d21babda305dc648f31cd3eaa8e43c0be2f522e887d3582bc26`
3. `6d72148a4cfc5e3b4478d9113657256e932541bfefefa339262fd089d43029e0`
4. `70e4f4291b736681eb825cb52f9c53ea8e4eb66995fb8810cbfac5a345407b36`
5. `f8048ca9d149c98e7f6839864bdd9146bcd8d1c40e3c33b0ded426bc6c0fd862`
Direct A/B receipt: `08378c7f757420a7abf863ef7b5f4a617d26fe0d9f7e3231547abf9ddce07ac5`. Source versions differ across exploratory attempts as documented; do not treat these as matched releases.

**Critical limitation:** the local existing `src/tokenizer_engine/compounds.py` was manually reconstructed and is **not GitHub-source-byte-identical**. The new ranker/tests and authored fixture were matched; the *full checkout* and optional neural/full repository test suite were **not** executed. The benchmark scripts can regenerate separate receipts from a true clean checkout; original full raw receipts are *not checked into GitHub*. The source checksums are not permission or linguistic-evaluation evidence.

## Conclusion / no release promotion

This work establishes a distinct, inspectable **exactly ordered integer quantized compound-ranking mathematical method** with bounded reusable lexical edges and a one-DP snapshot. It fixes a demonstrable stable-top-k issue **in the new model only**, including unknown fallback ties; the historical float model remains available and untouched. It does **not** establish better real Swedish segmentation, generative tokenizer token count, causal bits-per-byte, word-sense disambiguation, model quality or overall performance. No default consumer cutover. Use the existing EXP016 float snapshot for efficient ordinary repeated consumers unless exact quantized-order semantics are specifically required. Real Swedish source rights/bytes pending data-index #446 / data-acquisition #562.
