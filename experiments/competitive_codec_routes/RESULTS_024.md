# EXP024 — Competitive SentencePiece compound routes and full on-demand cost

**Completed 2026-12-14 on an exact GitHub checkout.** Status: *positive byte-exact component savings on a historical authored synthetic fixture; substantial negative cold-latency result; no language-model promotion*. The pre-run [PROTOCOL_024.md](PROTOCOL_024.md) was committed at `4eb1b72f7efb60adf2f7881947d457a470a23fa0`, before fitting or timing. The tested implementation was frozen at commit `7b36513e647259d4a2ead7de24a831c5906f7a67` (original benchmark source hash in receipt).

Unlike EXP021–023's 313-word cohort where every compound alternative was dominated, EXP024 uses the **frozen EXP008 fixture** with 122 train / 98 validation / 93 test independently authored Swedish-inspired wordforms and 37 synthetic lexical entries. This reuses the original EXP012 test forms: it **replays historical evidence, not an independent natural-language holdout**. No publisher originals, private corpora, new human labels or pretrained weights were used.

## Genuine six-model grid, exact public routing

Exactly six real SentencePiece 0.2.1 C++ models were trained using the original EXP012 whole-word/raw or 50/50 hybrid whole-and-component training recipe; BPE requested caps 384/512, Unigram requested 512. Identity normalization, byte fallback and the historical trainer flags were retained. All models were trained **only on 122 synthetic training words** (with the original repetitions/lexeme lines); no test or validation forms were trained on as full forms. Models were ephemeral; raw and path-insensitive protobuf SHA-256s, actual vocabulary sizes, source code and training text fingerprints are in the frozen receipt.

### Held-out 93-word synthetic test: exact token counts

| Codec and training policy | Realized vocab | Ordinary whole IDs | Original EXP012 adaptive IDs | Public route k=1 | Public route k=16 | Accepted compound words |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BPE384 raw | 384 | 215 | 211 | **211** | **211** | 4 |
| BPE384 hybrid | 384 | 222 | 218 | **218** | **218** | 4 |
| BPE512 raw | 512 | 198 | 194 | **194** | **194** | 4 |
| BPE512 hybrid | 512 | 194 | 191 | **191** | **191** | 3 |
| Unigram512 raw | 379 | 338 | 338 | 338 | 338 | 0 |
| Unigram512 hybrid | 371 | 336 | 336 | 336 | 336 | 0 |

**The public, decoder-verified k=1 route recovers the original EXP012 adaptive token totals exactly in all six model arms.** Increasing the lexical search to k=16 added **zero additional token savings** in this cohort. BPE512 hybrid's *within-model* 194→191 is 3 fewer IDs on three forms; compared across distinct training policies, raw whole BPE512 198→hybrid adaptive 191 is the previously published **7/198 = 3.54% synthetic improvement**, **not newly discovered accuracy or a generative-language-model improvement**. BPE384's raw whole 215→hybrid adaptive 218 **regresses** by 3. Unigram has unequal realized vocab sizes (379 vs 371) and no within-model adaptive benefit, so do not claim matched-vocabulary superiority.

For every model, every **validation/test** word has a complete original per-word record with UTF-8 byte lengths, the EXP012 and public route token counts, k=1/k=3/k=16 progression, selected whole/compound decision, candidate outcomes, conservative known-word protection, physical compiled callback counts, unknown tokens, and flags for byte-exact reconstruction and full k=(1,3,8,16) compiled-versus-direct route equality. That is **6 × (98+93) = 1,146 per-word model observations**, or **4,584 verified compiled/direct depth comparisons**. The first 93-word test has 4 accepted BPE compound routes for raw BPE384/BPE512 and hybrid BPE384, 3 for hybrid BPE512, and none for either Unigram arm. The accepted paths reconstruct the original bytes with the **unchanged** SentencePiece decoder. The known-simplex safe-whole policy is retained.

### Actual one-shot cost includes lexical preparation

The ordinary codec-only baseline encodes and decodes each of 93 test words. The new one-shot arm **also** performs `prepare_compound()`, `route_decision(k=3)` and the final output decode. This is the complete additional route implementation overhead; the arms intentionally perform different work and should **not** be reported as two alternative equally cheap codec implementations.

| Model | Ordinary codec-only median | Complete one-shot lexical route median | Codec-only / full route | Interpretation |
| --- | ---: | ---: | ---: | --- |
| BPE384 raw | 0.350 ms | 4.526 ms | **0.077×** | ≈12.95× slower |
| BPE384 hybrid | 0.582 ms | 8.355 ms | **0.070×** | ≈14.36× slower |
| BPE512 raw | 0.348 ms | 4.499 ms | **0.077×** | ≈12.92× slower |
| BPE512 hybrid | 0.344 ms | 4.514 ms | **0.076×** | ≈13.11× slower |
| Unigram512 raw | 0.285 ms | 4.389 ms | **0.065×** | ≈15.41× slower |
| Unigram512 hybrid | 0.285 ms | 4.429 ms | **0.064×** | ≈15.52× slower |

**Reject automatic routing for one-off codec use on this evidence.** The extra lexical DP and candidate decoding cost significantly more wall time than the observed 3–4 saved BPE tokens in this small cohort.

### Actual repeated depth-routing cost (lexical snapshots prepared before timing)

| Model; 93 × four ranked-depth requests | Four direct routes | EXP023 compiled routes | Direct / compiled |
| --- | ---: | ---: | ---: |
| BPE384 raw | 11.415 ms | 7.691 ms | **1.484×** |
| BPE384 hybrid | 6.693 ms | 4.327 ms | **1.547×** |
| BPE512 raw | 6.742 ms | 4.405 ms | **1.531×** |
| BPE512 hybrid | 6.828 ms | 4.325 ms | **1.579×** |
| Unigram512 raw | 6.476 ms | 4.254 ms | **1.522×** |
| Unigram512 hybrid | 6.458 ms | 4.281 ms | **1.509×** |

With source already prepared, compiled-route reuse is a positive component optimization **even when some shorter candidate routes are actually accepted**. It does not pay for its initial lexical analysis when only one inference route is needed. The explicit two-core CPU timings use **nine alternating timing pairs for each mode and model**: 6 models × 2 modes × 9 = **108 raw timing pairs**, with 216 individual timed arm observations. All original observations including negative cold results are retained.

## Verification and provenance

- Exact checkout and successful independent audit: [GitHub run #49309208564](https://github.com/Hugloss/tokenizer-engine/actions/runs/49309208564), job `151721877367`. **11/11** independent corruption/auditor controls + **9/9** original EXP023 compiled-depth tests passed. Original benchmark trained all six models, checked 1,146 per-word records and verified every original byte and compiled-vs-direct result. No skips/failures reported in that focused run.
- Original uncompressed evidence SHA-256 `b47246f83ac9174c4a47a90343256779f1116e933c8eeee3812b5319b32eccf6`, **1,164,831 bytes**. The complete **lossless XZ receipt** [receipt_024.json.xz](receipt_024.json.xz) is **11,324 bytes**, SHA-256 `023d6a669c5a57837da9c03d0a82f2315698345397c4ace6d8f889d83f4a0c06`, Git blob `dc2f1ba566c439bee7bbec2d4ed0d09938538f82`. It includes all six original trainer/model identity reports, 1,146 individual output rows, grouped totals, 108 complete timing pairs with paired/rotation digests, and exact per-model/split public-route output digests.
- The [independent no-fitting auditor](audit.py) validates original source-file hashes, fixed fixture train/validation/test assignment, original training-source exposure, all six model arms and requested vs actual vocabulary sizes, byte/ID conservation, accepted/known-word controls, grouped/per-word sums, historical BPE512 anchors, and all 108 unmodified timing pair records. [Eleven mutation tests](test_audit.py) reject fabricated improvements, source identities, label leakage, missing arms, altered timestamps and safety violations.
- One named limitation: the auditor validates stored route-signature SHA-256 *format* and the benchmark independently checked all direct/compiled route objects before hashing. It does not independently retrain each model from raw original inputs or reconstruct each route from the receipt without SentencePiece model files. Do not treat it as human gold validation or model-source rights attestation.
- No modification to EXP012, EXP014, EXP019–023 original frozen experiments or public routing behavior. No permanent CI intended. A full package neural/PyTorch suite and natural Swedish held-out model quality were not measured.

**Conclusion:** A more general public router can reproduce the small historical BPE hybrid token savings and EXP023's compiled multi-depth reuse is measurably helpful for repeated requests. But a stand-alone lexical analysis per word is **~13–16× slower** than regular SentencePiece encoding. Neither token-count reduction nor component speedup is evidence of better causal LM bits per original UTF-8 byte; production adoption requires a realistic repeated workload, amortized source work, and rights-cleared natural Swedish data.
