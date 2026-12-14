# EXP017 — End-to-end snapshot + token-ID routing integration

**Pre-implementation integration protocol; 2026-12-14.** No new LM fitting, morphology model, real Swedish data or test-time optimization decisions. Main base is `bf46348b9677227404b20001365a82e73ef44a80`, after merged EXP012, EXP014 and EXP016. Keep this effort out of currently open PR #19 evidence-ledger paths.

## Goal

Verify that `tokenizer_engine.compound_snapshot.prepare_compound` and `tokenizer_engine.compound_routing.route_decision` can be composed by separate downstream consumers *without* another lexical scan, while retaining the original ambiguous/unknown hypotheses, exact UTF-8 bytes and the unmodified token-ID decoder. Make a public usage path easy to discover. Do not silently force expansion of ambiguous known words or claim semantic quality.

## Scope

- Add a dedicated integration test module on real merged public APIs, including an independently instrumented `CompoundTokenizer`, one 16-wide snapshot, separately requested k=1 and k=8 routes, two different deterministic, ordinary decoders, Unicode with linking forms, no-match/empty/NUL, known-word-vs-compound lexical collision, and deliberately invalid concatenated decode.
- Require precisely **one** original analyzer/DP call per prepared snapshot and **zero** subsequent analyzer calls in either downstream `route_decision` invocation, with every output decoding exactly from its ID stream alone. Full lexical decision/hypothesis metadata must remain publicly accessible and immutable.
- Use only controlled toy token IDs and byte codecs to test the contract; no trained model or real Swedish corpus is loaded. These authored examples test function composition and safety, not actual token fertility or contextual meaning.
- Update the previously merged EXP014 written evidence **only** by a new post-hoc correction, using the immutable EXP012 receipt's verified raw training hash `d2551cc21d1345bf7fdab57f73ef38fc382ede334be322b094f7c3a46e076f30`, 191 validation/test forms × four model-cap arms, and equal per-word raw counts. Correct the earlier **198→196** prose to archived **198→194**, preserve the original source discrepancy as an explicitly resolved documentation error. Do not modify frozen EXP012/EXP014 model or results receipts.
- Add a caller guide: `prepare_compound` once, choose `decision_top_k(k)` for multiple consumers, pass to `route_decision` with a caller-provided codec; keep learned word senses with `sense_router` task separate.
- Run focused local tests on two CPU-affinity cores with exact Python hash identities for newly created files. If dependency sources are not a clean, byte-identical checkout, mark verification scope explicitly and do not claim clean-tree or full-repo certification.

## Acceptance

The compound-workflow test module passes, incorrect decodes are never returned, lexical ambiguity remains conservative, and the original retrieved EXP012/EXP014 764 comparisons remain unchanged. Documentation references exact prior archive evidence. Merge only conflict-free reviewed changes, without introducing hosted CI or changing historic model claims.

## Remaining research gates

Natural Swedish segmentation/false-positive measurements, rights-gated annotation sources (data-index #446 / data-acquisition #562), exact historical top-k DP tie correctness, model latency and generative LM causal BPB remain separate, not fixed by integration.
