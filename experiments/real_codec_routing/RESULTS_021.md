# EXP021 — Real SentencePiece route reuse: benchmark completed, no promotion

**Completed 2026-12-14. Result: negative/mixed component performance.** The protocol was committed *before* benchmark code or measured results at commit `9820df132f37004be52b87da01a047140da0a31e`. The real-codec benchmark itself and independent auditor were frozen at `14e0d3b1ee32ea6f55b12840b3f70cff740bb33b`; the original `receipt_021.json` contains every raw timing pair, recorded exactly from a successful clean-checkout run. Nothing is tuned to the measured outcomes.

## Measured routed workload

Actual C++ SentencePiece version **0.2.1**, trained in a temporary directory on 313 independently authored Swedish-inspired synthetic combinations repeated 16 times plus 37 roots. BPE requested/realized **512/512** pieces; Unigram **512/332**. Both use a frozen normalization/byte fallback recipe and model SHA-256 identities recorded in the receipt. No model file, external corpus, pretrained weights or company descriptions are committed.

Each family is compared across 313 words with either four `k=(1,3,8,16)` ranked decisions per word or one cold `k=3` request, a genuinely unchanged codec, and nine alternating direct/reuse timing pairs. A source `CompoundSnapshot` is prepared only once per word, before timing. No lexical source rescans or model training occur during timed routing. Running on **two pinned CPU cores [0,1]**, Linux, Python **3.11.18**, hashseed **0**.

| Actual codec / route workload | Direct median | Reuse median | Direct ÷ reuse | Result |
| --- | ---: | ---: | ---: | --- |
| BPE, 313 × four depths | 18.906 ms | 18.690 ms | **1.012×** | Below preregistered 1.05× gate: **not a win** |
| Unigram, 313 × four depths | 17.210 ms | 18.040 ms | **0.954×** | Regression |
| BPE, 313 × single cold depth | 4.908 ms | 8.989 ms | **0.546×** | Regression |
| Unigram, 313 × single cold depth | 4.368 ms | 8.416 ms | **0.519×** | Regression |

Exactly **36 paired observations** (9 × 4 cells) are archived, including every negative control and observed jitter; medians alone are not substituted for raw data. The [independent auditor](audit.py) recomputes median and outcome labels, validates per-cell observation digests, source file hashes, full route-signature identity and call accounting.

### Callback accounting and correctness

Across each **four-depth** model run, exact public route/candidate results and chosen UTF-8 bytes matched between direct and reuse for **1,252/1,252** source decisions. Actual encoder calls fell **3,724→931 (−75%)** and decoder calls fell **1,252→313 (−75%)**. Logical per-call router counters are unchanged. Cold runs retain **931 encoder** and **313 decoder calls** in both arms: the slower session has no reuses. Across both models and both depth conditions the preflight checked **3,130 decisions per arm**, or **6,260 complete direct/reuse routes**.

**Important representativeness limit:** In this trained-on-words construction, every multi-part candidate had `dominated` status and every route selected `whole`. Thus this verifies caching/overhead with real codecs but does **not** isolate competitive accepted compound paths or demonstrate token count savings. Running a language model was not part of this design. The whole-source word encoder and decoder did reconstruct the original UTF-8 bytes for every checked route.

### Exact execution, provenance and gates

- Pre-registration: [PROTOCOL_021.md](PROTOCOL_021.md); preregistration commit `9820df1`.
- Frozen code in PR [#28](https://github.com/Hugloss/tokenizer-engine/pull/28), exact checkout head `14e0d3b`.
- [Completed GitHub verification run #49300192246](https://github.com/Hugloss/tokenizer-engine/actions/runs/49300192246), job `151690162617`. Exact checkout: **9/9** original EXP019 public API tests + **10/10** EXP021 auditor mutation controls; **19/19**, zero errors/skips. The training/benchmark and independent receipt audit succeeded in that run.
- Original [receipt_021.json](receipt_021.json) preserves full source SHA-256s, model SHA-256s, training SHA-256, callback/evidence digests and raw per-pair numbers. This receipt was copied from the exact successful workflow job logs and committed unchanged to the research directory; the models themselves are ephemeral.
- The verifier rejects missing/altered paired observations, silent parity changes, contradictory callback hits, forged cold wins and missing negative cases. Auditor checks source hashes against the current tree. No broad full-repository test suite or real Swedish corpus assessment is claimed.

**Decision:** Existing `route_decision()` stays the default. `RouteReuseSession` stays opt-in, for workloads *independently measured* to have expensive repeated callbacks. EXP019's 2.269× deliberately heavy-codec result is not representative of these cheap SentencePiece callbacks. EXP020's 10.08× benefit is a **different operation** (repeated dense lexical scoring), not comparable to this codec route benchmark.

**Next separate experiment:** Compare component-trained, actual codec distributions, held-out unseen word families and competitive compound routes under a newly preregistered design. Do not select tokenizer/model hyperparameters using this frozen receipt as a test-set target. Real Swedish CoDeRooMor source bytes and rights remain unverified; its dataset catalog is owned by `data-index`.


## Three further independent exact-checkout timing runs (all negative / below gate)

The temporary verification workflow was also run successfully on commits `614880a`, `2cda94a`, and `31e5145`, preserving **three more original raw receipts**, not replacing the preregistered first run. Each replay uses the same fixed source SHA-256s, identical training-text SHA-256 and 313-word preflight, nine new timing pairs per cell, identical model *vocabulary counts*, and exact **identical per-model route-output SHA-256 digests** across all four runs. Across the four completed runs that is **144 paired timing observations**, and none of the eight warm-family comparisons exceeded the original 1.05× gate.

| GitHub run | Four-depth BPE | Four-depth Unigram | Cold BPE | Cold Unigram |
| --- | ---: | ---: | ---: | ---: |
| [#49300192246](https://github.com/Hugloss/tokenizer-engine/actions/runs/49300192246) — frozen original | 1.012× | 0.954× | 0.546× | 0.519× |
| [#49300363437](https://github.com/Hugloss/tokenizer-engine/actions/runs/49300363437) — [raw receipt](receipt_021.replay_49300363437.json) | 0.998× | 0.936× | 0.539× | 0.512× |
| [#49300644488](https://github.com/Hugloss/tokenizer-engine/actions/runs/49300644488) — [raw receipt](receipt_021.replay_49300644488.json) | 0.937× | 0.863× | 0.502× | 0.466× |
| [#49301154696](https://github.com/Hugloss/tokenizer-engine/actions/runs/49301154696) — [raw receipt](receipt_021.replay_49301154696.json) | 1.002× | 0.957× | 0.544× | 0.515× |

**Model-serialization limitation:** Despite identical training text hashes, 512/332 realized vocabulary counts, source hashes and route-result digests, each run's *serialized model SHA-256* differs. These are **not byte-identical models across runs**. That does not invalidate each run's paired comparison (both arms share the same model object within the run), but the cause of distinct model-file bytes is not established; neither cross-run exact model provenance nor full model training determinism is claimed. Keep every observed model hash in its original receipt.

An intermediate run [#49300798797](https://github.com/Hugloss/tokenizer-engine/actions/runs/49300798797) correctly **failed the provenance integration gate** because its feature branch referred to the newly merged EXP020 review while still lacking EXP020's source directory. The branch was synchronized with current `main` via a two-parent merge, and [#49301154696](https://github.com/Hugloss/tokenizer-engine/actions/runs/49301154696) then passed the full inventory gate: **23 reviewed studies, 25 evidence families**, 40/40 research-tool tests, 9/9 EXP019 public tests and 10/10 EXP021 auditor mutation controls. This failure and subsequent resolution are preserved.

**Final supported conclusion:** The opt-in route cache works and produces reproducibly equal outputs on this synthetic fixture. It does **not** show a useful speedup for these genuinely trained SentencePiece codecs, even with 75% fewer physical callbacks. Do not silently drop either cold regressions or the differing serialized model identities.
