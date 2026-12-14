# EXP023 — Exact compiled route prefixes for repeated consumer depths

**Original benchmark completed on exact GitHub checkout on 2026-12-14.** Experimental task-neutral **opt-in** API, not a generative tokenizer, Swedish morphological evaluator or default replacement.

## Frozen protocol and public evidence

[Preimplementation PROTOCOL_023.md](PROTOCOL_023.md) was committed at `020f8f9ba6b68d2e890dafeeb70a8edc595bdf3b`. The source of the original full 313-word paired benchmark is frozen in `receipt_023.json`, with SHA-256 of every source file. The focused run was [GitHub Actions #49307384308](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307384308), an actual clean checkout on Python 3.11.18, SentencePiece 0.2.1, exactly CPU affinity [0,1] and hashseed 0.

The new `tokenizer_engine.compiled_route_depths` module provides `CompiledRouteDepths` and `compile_route_depths(snapshot, encode, decode, depths=(1,3,8,16))`. It delegates **all** original ID validation, UTF-8 byte verification, lexical candidate checks and conservative known-word routing to exactly one unchanged `route_decision()` call at the highest requested rank. It then derives every lower-ranked route's complete public dataclass including logical encode/decode counts, cache hits, candidate order, reason, selected token IDs, lexical decision and saved-token count. `CompiledRouteDepths.full_route`, `routes`, `route(k)`, `physical_encoder_calls` and `physical_decoder_calls` expose the complete derived work. No global cache or second lexical walk.

### First preregistered real-codec timing result

One actual SentencePiece BPE and one Unigram model were trained with **EXP021's frozen synthetic text and trainer recipe**; the original model bytes and path-insensitive protobuf fingerprint hashes are in the receipt. No experimental training or lexical analysis occurs in a timed section. Model caps requested = 512, realized BPE **512** and Unigram **332**. Their original UTF-8 input bytes and source schema are unchanged from EXP021.

| Codec, 313 words × 4 ranked depths | Direct four full routes | EXP019 session | EXP023 compiled routes | Direct / compiled | Gate >1.05× |
| --- | ---: | ---: | ---: | ---: | --- |
| BPE | 27.870200 ms | 29.013862 ms | **23.891487 ms** | **1.1665×** | PASS |
| Unigram | 23.915522 ms | 26.919743 ms | **21.821593 ms** | **1.0960×** | PASS |

Nine rotated three-arm rounds per family. All direct/session/compiled results are exactly identical for **1,252/1,252** decisions per family, including every public field; candidate and selected-stream exact bytes are independently verified. Physical encode/decode calls were **3,724/1,252** for direct and **931/313** for compiled; 75% fewer callback calls in the repeated-depth condition. The existing EXP019 session has the same physical counts but still incurs repeated route building.

### Critical negative control — one cold depth

| 313 independent cold k3 requests | Direct | EXP023 compiled | Ratio | Outcome |
| --- | ---: | ---: | ---: | --- |
| BPE | 7.357859 ms | 14.385277 ms | **0.5115×** | Regression |
| Unigram | 6.217174 ms | 12.948475 ms | **0.4801×** | Regression |

Nine rotated two-arm pairs per family, cold construction included. No decoder or encoder callback savings occur at one depth. **Do not enable compilation on one-shot paths.** The single-use regression is an original, preregistered complete result, not an excluded outlier.

### Strength and limitations

- Four frozen cells × nine rounds = **36 raw paired/triplet observations** (90 individual timed arm samples), all in [receipt_023.json](receipt_023.json). [The independent auditor](audit.py) validates every raw timing digest, medians, per-case route-signature identity, counts, model identities, source SHA-256s and negative outcomes; eleven mutation controls reject forged or missing evidence.
- Initial exact-checkout test run [#49307185997](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307185997) failed because the new test expected TypeError for an invalid boolean ID while the unchanged router correctly raises ValueError. Corrected **test** only. Second attempt [#49307284108](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307284108) passed **40/40 focused tests** but could not perform codec-model canonicalization because the temporary runner lacked protobuf. Third run [#49307384308](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307384308) installed protobuf and passed the full codec+receipt audit; both negative/failed attempts remain separately recorded.
- Real codec, **fictional training surfaces**. Every alternative on the primary 313-word fixture was **dominated** and all 1,252 routes per model selected whole-word IDs; no real compound token-count savings were demonstrated. Linked-compound **accepted** routes were separately covered by authored public API parity tests using a deterministic toy codec, *not* this SentencePiece training distribution.
- The win is for repeated `k`-depth **routing computation**, not better tokenizer quality, language understanding, causal bits-per-byte, generative inference or latency in vLLM. A source may be recomputed by the caller if the dictionary/codec changes; the public snapshot is not a rights proof.
- The compiled full-depth route **eagerly validates higher-ranked candidates**. A malformed high-depth alternative may cause compilation failure even when a direct low-depth request would succeed. This is a deliberate fail-closed distinction and why the API is opt-in. Avoid using on mutable or nondeterministic codec callbacks.

**Decision:** Positive measured component optimization for multi-depth repetition. Keep `route_decision()` as the safe default and `RouteReuseSession` as a separate explicitly controlled alternative. The new compiled depth plan does no additional training, normalization or source-file reading.

## Reproduce

```bash
PYTHONPATH=src PYTHONHASHSEED=0 python -m unittest discover -s tests -p test_compiled_route_depths.py -v
PYTHONPATH=src PYTHONHASHSEED=0 python -m unittest discover -s experiments/compiled_route_depths -p test_audit.py -v
PYTHONPATH=src PYTHONHASHSEED=0 python experiments/compiled_route_depths/audit.py experiments/compiled_route_depths/receipt_023.json
# Optional SentencePiece==0.2.1 and protobuf for a fresh fit; output must be new.
PYTHONPATH=src PYTHONHASHSEED=0 python experiments/compiled_route_depths/benchmark.py --output /tmp/exp023-replay.json
```


## Subsequent complete two-core reruns (unplanned, preserved separately)

Five additional workflow executions occurred during documentation, research-inventory synchronization and exact-checkout qualification. **None was preregistered as an independent external cohort**, and they are never substituted for the frozen first benchmark. The original source SHA-256s, corpus SHA-256, full route-output SHA-256s, realized 512/332 vocabulary sizes and source-matched Python+SentencePiece environment are identical across all six successful executions.

| GitHub run | Four-depth BPE | Four-depth Unigram | Cold BPE | Cold Unigram |
| --- | ---: | ---: | ---: | ---: |
| [#49307384308](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307384308), original | 1.167× | 1.096× | 0.511× | 0.480× |
| [#49307487722](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307487722) | 1.193× | 1.114× | 0.536× | 0.505× |
| [#49307741167](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307741167) | 1.188× | 1.105× | 0.527× | 0.505× |
| [#49307863067](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307863067) | 1.185× | 1.108× | 0.517× | 0.490× |
| [#49307926179](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307926179) | 1.266× | 1.185× | 0.595× | 0.558× |
| [#49307961210](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307961210) | 1.163× | 1.121× | 0.536× | 0.508× |

**Total six complete runs:** 216 paired/triplet rounds, 540 original per-arm timing observations. All **12 repeated-depth family results** pass the original 1.05× threshold, and all **12 cold family results** regress. Complete additional original JSONs, each with its own independent 9-round timing hashes, model hashes and byte-exact route identity digests, are retained as:

- [Unplanned complete replay #49307487722](receipt_023.replay_49307487722.json)
- [Unplanned complete replay #49307741167](receipt_023.replay_49307741167.json)
- [Unplanned complete replay #49307863067](receipt_023.replay_49307863067.json)
- [Unplanned complete replay #49307926179](receipt_023.replay_49307926179.json)
- [Unplanned complete replay #49307961210](receipt_023.replay_49307961210.json)

### Model identity and WSD005 provenance reconciliation

The **serialized** SentencePiece model files have different SHA-256 hashes between executions because their training paths differ. To test specifically for path-only differences, the experiment also clears the trainer-protobuf `input` and `model_prefix` fields and hashes the deterministically serialized remaining protobuf. Across **all six runs**, the resulting canonical BPE and Unigram SHA-256 fingerprints were respectively:

- BPE canonical: `e1d3884d904ba8d77846196150aaac8043d18d4bf9933330507e1ec099ce8ddf`
- Unigram canonical: `3e4c46e5da7ed3dd155307b4ee570dd04928991bd3c9214a416c3ebb128f0633`

This supports *path-insensitive model-byte equality for these six training results*, **not** determinism of every possible SentencePiece run. Full original raw model fingerprints remain in each receipt. The independent auditors validate receipt source identities and every timing pair; no model checkpoint is committed.

An interim research-ledger check found that the EXP023 branch was based before WSD005's source-only review joined `main`. The branch was synchronized via a two-parent merge without losing WSD005's source evidence. [Run #49307961210](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307961210) passed **40/40 focused routing/audit tests**, **48/48 research infrastructure tests**, strict verification of **28 reviewed study directories and 30 evidence families**, and the independent audit of the frozen original EXP023 receipt. This is a focused combined suite, not a complete PyTorch/neural package qualification.
