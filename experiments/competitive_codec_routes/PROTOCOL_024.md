# EXP024 — Competitive actual SentencePiece compound routes, cost and exactness

**Preregistered before model fits or performance measurement** at base `9f20a3b45ffb80dbf16206657210ca53965ee943`. This is a new, source-neutral experiment; the original EXP012, EXP014, EXP019–023 benchmarks, trained model identities, receipts and implementation MUST remain untouched.

## Problem
EXP021–023 measured real SentencePiece routing where all compound alternatives were dominated and the whole word was always selected. EXP012 independently reported true 3/194 same-model BPE512 hybrid-encoded held-out token savings and 7/198 versus raw whole-word baseline (synthetic forms). We must measure whether the **public, safe** `route_decision` and compiled multi-depth route APIs actually recover competitive short paths under that hybrid training regime, rather than only testing routing machinery on an uncompetitive fixture. Also measure full **one-shot lexical analysis overhead** against ordinary SentencePiece, not just callback reuse.

## Frozen source and model grid
- Reuse the exact `experiments/compound_lattice/fixture.py:make_fixture()` source-neutral 37-entry lexicon, **122 train / 98 validation / 93 test forms**. No real Swedish gold; label groups include synthetic 2/3 part, linking, elision and known simplex.
- Reuse EXP012's frozen `experiments/hybrid_compounds/benchmark.py:mixed_training_text()`, EXP011 `reference.options()`, EXP011 `reference.surface_parts()` and encode/decode functions without modifying them.
- Model grid **6 fits**, no test-informed choice: BPE384 raw/hybrid, BPE512 raw/hybrid, Unigram512 raw/hybrid. Request 384/512, retain actual vocab counts. Fixed trainer options from EXP012: identity normalization, no dummy prefix, byte fallback, no whitespace splitting/stripping, no model download, two CPU cores/trainer threads, no random subsampling. Check exact training-original-byte exposure across policies and store model source SHA and path-insensitive protobuf fingerprint as in EXP023.
- Train only on `train`; *validation and test cannot appear as training full forms*. No semantic supervision, publisher dataset or private annotation.

## Fixed evaluation arms (all six trained models; both validation + test)
- `whole`: ordinary SentencePiece encoding of a full original word (one standard decoder, exact UTF-8 bytes).
- `exp012_min_of_two`: EXP012's original direct lexical `surface_parts()` analysis + component encodings, selecting fewer actual IDs, ties whole; check original ordinary decoder. This is a historical control, not a new inference algorithm.
- `route_k1` and `route_k16`: existing `prepare_compound` and public `route_decision`, keeping conservative known-word protection. Record candidate outcomes `accepted`, `dominated`, `decode_mismatch`, `decode_error`, selected compound count, per-group token savings, and parity against whole and EXP012 minimum-of-two. No conversion/sidecar decoder.
- `compiled_4k`: EXP023 opt-in `compile_route_depths` on the same prepared snapshot; ensure *complete public result* parity with four independent direct calls at k=1,3,8,16. Record physical callbacks and any cold/candidate selection regressions.
- Preserve all 191 validation/test original per-word comparisons per model; exact UTF-8/UNK counts, known simplex control, capped token savings and any mismatch. No test tuning.

## Performance experiment (test set only)
- Exactly 2 pinned CPU affinity cores, `PYTHONHASHSEED=0`, SentencePiece 0.2.1 / protobuf optional. **Nine** deterministic alternating direct/compiled timing pairs, plus **nine** alternating ordinary-codec-only versus `prepare_compound + route_decision(k3)` pairs, per model. The latter includes lexical preparation and is a realistic single-use cost, not comparable to EXP023's prebuilt snapshot benchmark.
- Record original nanosecond timings, input/model/benchmark SHA, per-cell route-output digests and physical encoder/decoder calls. Fail closed if direct versus compiled outputs differ; do not treat independent whole word versus compound model training as matched without checking realized vocab.
- Primary experimental output is exact accepted-route/token-savings evidence; if there are no accepted routed candidates, preserve it as a negative. Performance speedup is separate and only qualified with exact route parity. Never infer language-model quality from fewer tokens.
- Independently audit all receipts including *negative outcomes*, source identity, 6-model grid, original corpus shapes, per-item counts/sums, full digest and original timing pairs.
- No production API change planned; do not merge on a fabricated improvement. This is **synthetic recombination only**, not real Swedish morphology, calibrated semantic ambiguity, natural-corpus compression or causal LM bits per original UTF-8 byte.

## Reproduction
`PYTHONHASHSEED=0 PYTHONPATH=src python experiments/competitive_codec_routes/benchmark.py --output /tmp/exp024.json`, then `python experiments/competitive_codec_routes/audit.py /tmp/exp024.json`. All models trained in disposable temporary storage. Temporary GitHub Actions removed after exact-checkout verification.
