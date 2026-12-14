# EXP021 — Real SentencePiece codec route-reuse crossover (pre-run protocol)

**Frozen before measurements.** Independent of open EXP020's compound lexical-edge reranker. EXP021 makes no production changes and must not edit EXP019's frozen benchmark, source or receipts.

## Question
Does opt-in `RouteReuseSession` improve *compound-routing wall time* with actual C++ SentencePiece BPE/Unigram encode/decode callbacks, as opposed to EXP019's artificially expensive toy codec? Preserve cold single-use cost and negative outcomes. Do not equate this with generative-LM throughput or Swedish boundary accuracy.

## Controls
- Reuse the **existing** `experiments/route_session/benchmark.py` ROOTS and `make_decisions()` synthetic lexical fixture: 313 distinct authored compound-like words, one `prepare_compound` per word and four immutable `decision_top_k` depths (1, 3, 8, 16).
- Train **two genuine SentencePiece codecs** (`bpe`, `unigram`) with deterministic source-neutral training text: the same 313 input words repeated 16 times, followed by the 37 ROOTS once. Preserve case, Unicode and exact original byte forms; no Swedish publisher datasets or pretrained weights.
- Exactly one 512-piece requested vocabulary per family; `byte_fallback=True`, `normalization_rule_name=identity`, `add_dummy_prefix=False`, `remove_extra_whitespaces=False`, `hard_vocab_limit=False`, two training threads, no random subsampling. Report realized vocabulary sizes, SentencePiece version, model SHA256 and training-text SHA256.
- Single-machine two-CPU-affinity process, `PYTHONHASHSEED=0`, 9 paired alternating-order timing rounds per family and route-depth scenario. Model training and lexical analysis are **outside** measured routing.
- Per family evaluate `repeat_k1_3_8_16` (313 × 4 route calls) and `cold_k3` (313 × 1), with new per-word sessions for each arm. Thus 4 family×scenario cells; 18 paired observations per family. No repeated entire lexicon scanning.
- Validate exact `CompoundTokenRoute` equality, including **every candidate and counter**, before any timing. Check chosen ID streams with the *unchanged* SentencePiece decoder for exact UTF-8 round trips; retain all rejected/non-exact candidate outcomes instead of hiding them.
- Independent auditor checks input identity, raw paired timing sets, arithmetic, parity digests, callback savings and source hashes. All four cells and all 36 paired runs are required; regressions cannot be omitted.
- Report median direct/reuse wall time, speedup ratio, underlying callback counts, token savings per codec and any decode mismatch. `>1.05×` repeated routing and exact parity is a provisional component-level performance win only; `≤1.05×` is not a promotion. Cold-use regressions remain explicitly reported.
- Limit benchmark to local CPU codec routing. No vLLM model, pretrained weights, actual Swedish gold, causal LM loss or downstream quality measured. Do not promote automatic sessions from this experiment alone.

## Reproducibility
`PYTHONPATH=src PYTHONHASHSEED=0 python experiments/real_codec_routing/benchmark.py --output /tmp/exp021.json`; then `python experiments/real_codec_routing/audit.py /tmp/exp021.json`. SentencePiece is a **research-only** optional dependency. No package-root dependency or default router changes.

If the actual codec or environment fails its checks, record the failure, do not claim a completed benchmark. Models are trained in a temporary directory, never committed. All successful raw timings are saved under `receipt_021.json`.
