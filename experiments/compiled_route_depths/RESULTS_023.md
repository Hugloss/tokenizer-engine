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
