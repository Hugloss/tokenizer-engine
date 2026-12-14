# EXP017 — Post-merge compound snapshot and ID-route integration

**Completed 2026-12-14; authored control tests only.** Protocol committed **before implementation** at commit `41d1209bed6293140cee171f0e39860dd60a271d`. Base main `bf46348b9677227404b20001365a82e73ef44a80` already contains merged EXP012, EXP014 and EXP016. The integration does not train a model, modify lexical scoring, change tokenizer vocabulary, run heavy hosted CI or claim new natural-language prediction quality.

## Result: multiple consumers reuse one derived object

- `CompoundTokenizer` instrumented to count calls to its existing `analyze` DP. Preparing one `CompoundSnapshot` makes **exactly one** lexical analysis (full k=16). Requesting k=1 and k=8 slices, and routing them through **different codec objects**, triggers **zero additional lexical DP calls**.
- A constructed codec represents `skogsväg` as the two IDs for `skogs` and `väg`, while a character codec uses the unmodified whole-word stream. Both ordinary decoders return original UTF-8 bytes **from IDs alone**; original `decision`, alternatives and byte positions are preserved.
- Conservatively protected full-lexicon `foobar` with competing `fo+obar` stays whole for k=1/3/8/16. Research-only `protect_known_words=False` permits a decoded-byte-verified constituent route; no claim that its meaning is correct. Zero additional DP calls across those five consumers.
- Unicode `snöväg`, morphophonological `arbetsplats`, empty text, emoji, NUL and Devanagari retain exact original bytes; forged shorter non-reconstructable concatenations are rejected with an explicit reason.
- Highly ambiguous 44-letter repeated-character case uses the same full-width lexical ranking for every consumer. Historical finite-beam floating-point top-k behavior remains unchanged; no exact numerical optimality is claimed.

**6/6 new integration tests passed** locally with no errors/skips, under two CPU-affinity cores `[0,1]`. Together with prior snapshot (7) and routing (11), the local `test_compound_*.py` selection completed **24/24** focused tests, no failures or skips. This count excludes optional neural, experimental SentencePiece and full repository tests.

The new integration test file's local Git blob SHA-1 was independently compared to GitHub: **`d1dc40943bd4da8926e607276b1deba66c8102bf`**, byte-identical to the committed file. **Important qualification:** the test harness reused a manually reconstructed local subset of older `compounds.py` / `compound_routing.py` sources that is semantically matching but not a byte-identical clean checkout. Therefore these are valid local integration diagnostics, **not an exact clean-source qualification** or full suite proof. Do not equate this file identity with an entire repository identity.

## Receipt reconciliation without changing model evidence

[EXP014 post-hoc correction](../compound_multiroute/RECONCILIATION_014_02.md) resolves an earlier written EXP012/EXP014 discrepancy using the original packed EXP012 receipt: both raw BPE512 adaptive totals equal **194**, not 196 vs 194. All **764** paired raw-whole/raw-adaptive per-word observations agree, and the original source/frozen model evidence is unchanged. The hybrid BPE512 primary **198→191 (−3.54%)** small synthetic holdout benefit remains; the top-8 negative (no extra saving over top-1) remains.

## Reuse impact and explicit nonclaims

[Public workflow](../../docs/COMPOUND_WORKFLOW.md) connects `prepare_compound()`, `decision_top_k(k)` and `route_decision()` with caller-provided codec callbacks and exposed candidate evidence. On the separate EXP016 313-word synthetic timing test, repeated ranking requests benefited, but one request did not. **EXP017 measures API correctness / work reuse only**, not a new speedup or model quality gain.

Independent Swedish morphological gold, disjoint source/lexeme holdouts, realistic no-split false positives, real tokenizer latency and causal next-byte bits-per-original-UTF8-byte remain unmeasured. Published rights metadata for CoDeRooMor does not itself constitute verified source admission. Pending issue #446 in data-index and #562 in data-acquisition.
