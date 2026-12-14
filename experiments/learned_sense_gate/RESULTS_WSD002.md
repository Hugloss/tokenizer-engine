# WSD002 — Learned family reliability and validation-gated semantic selection

**Status: completed deterministic *fictional-numerical* experiment, 2026-12-14; no Swedish WSD model promotion.** The toy generator explicitly assigns the gold sense to a hidden random class and generates provider votes from known numerical reliabilities. It is not a corpus of actual sentences, a test of dependency parsing, synonyms or compound splitting.

## Pre-fit source identity and eligibility
- [Fixed protocol](PROTOCOL_WSD002.md) committed at `401707de27391467b2b4612d0f4e8d0fae65e7bf` before source/runs. [Authored generator](fixture.py) committed at `4e06f3bd4e1bb7ae5b9361760af7af72a91629c4`.
- Model source `src/tokenizer_engine/learned_gate.py` Git blob `c42e164386213cdb0070aa056e1063467c829b53`, SHA256 `27ec90526f056163eccfa00f3758ee0a3c7adfa433a5f121e079f7421bdc1681`.
- Fixture SHA256 `f7aff2083e38a672dff1701591b546709dbbc329e93f00c7e306976fa4fa2f68`; benchmark SHA256 `23ce6d2b9bbc4579243ee1a8ad98ef15ae65ae97157558b33d64c0c3acfbed46`. Both frozen before the official fit.
- Exactly **400 train / 150 validation / 150 test / 150 shifted test** unique fictional IDs; seeds 12021/12022/12023/12024. No external licensed dataset, pretrained model, proprietary corpus, or classified business examples. Test and shift were not used to fit weights or to select the abstention threshold.
- Exactly **300** full-batch steps, LR **0.5**, L2 **0.1**, initialized to zero. Five scalar family weights + two sense biases. Two CPU cores (0,1), no hosted training.

## Complete observed metrics

| Measure | Equal-family validation | Learned validation | Equal-family IID test | Learned IID test | Equal-family shift | Learned shift |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rows | 150 | 150 | 150 | 150 | 150 | 150 |
| Selected | 16 | 79 | 7 | 83 | 19 | 66 |
| Abstained | 134 | 71 | 143 | 67 | 131 | 84 |
| Incorrect selected | 2 | 10 | 0 | **15** | 0 | **36** |
| Selected error | 12.50% | 12.66% | 0.00% | **18.07%** | 0.00% | **54.55%** |
| Selected coverage | 10.67% | 52.67% | 4.67% | 55.33% | 12.67% | 44.00% |
| Correct decisions, including abstentions on ambiguous | 35 | 83 | 29 | 80 | 41 | 45 |

Validation-only policy thresholds: equal-family **0.95** (16 selected, 2 unsafe); learned **0.70** (79 selected, 10 unsafe). The fixed **15% observed-error target** passes validation on both but **fails on IID test** for learned policy. There are 22 ambiguous fictional cases in each 150-row cohort; any selected ambiguous case counts unsafe.

Learned model weights, family order fixed by sorted names:
- lexicon: **+0.472103**
- noise: **−0.522127**
- semantic: **+0.315061**
- statistical: **+0.095987**
- syntax: **+0.998290**

Negative evidence retained:
- The synthetic noise source is adversarial in IID; the learner appropriately assigns a negative coefficient. In shift, its reliability changes from **30%** to **75%**, while syntax falls **83% → 56%**. The learned policy consequently produces **36/66** incorrect decisions among selected, compared with **0/19** for the much more selective reference.
- The learned policy reaches **83/150 vs 7/150** IID coverage, but **15** of its selected decisions are wrong. It is not an empirically reliable risk bound, a semantic model, or a recommendation to expand automatically.
- Three synthetic `bpe`/`unigram`/`wordpiece` provider names belong to the same **statistical** family. Only their strongest vote contributes. This is a declared correlation control, not a proof that evidence families are statistically independent.
- Shuffled-label and unknown-source tests retain negative controls. An infeasible validation risk budget produces `abstain_all`, not a relaxed hidden threshold.

## Source-neutral integration (additional engineering work)

`src/tokenizer_engine/learned_gate.py` provides supervised family fitting, a fixed baseline, normalized candidate scores, validation-only threshold selection, original raw evidence and uncertainty. `src/tokenizer_engine/selection_bridge.py` connects it to the merged WSD001 `ContextDocument`/`RoutedDecision`/approved-template renderer **without editing or invalidating the frozen model/benchmark source**.

For the phrase `Jag bilade upp golvet och bilade ner till Europa.`, the bridge tests inject explicitly authored evidence for the two meanings, selecting different senses per occurrence while retaining the original document. The independently approved grammatical surface template, not the learned softmax, authorizes any derived rewrite. These bridge tests use **manually set synthetic weights**, not the fitted WSD002 model.

## Receipt and verification

Original uncompressed canonical per-row JSON: **241,565 bytes**, SHA-256 `9436abc18b94ec2aca1b78389afa8cd90bc4774aec85311dff5d5a10def5f73a` (900 predictions = 2 arms × 3 cohorts × 150 rows). The full locally preserved XZ has **7,472 bytes**, SHA-256 `e565a50cb16c9d58448bd18e1cb2cd2d39a1991c7c6e759a6abace39f43562a8`. Due to GitHub text-only write restrictions, the committed artifact is [**3,546-byte packed deterministic replay**](receipt_WSD002.packed.json), SHA-256 `07afd60f3d7f0e470d0139e4943e74f2348d30bb5e610b9be28d4ab202dc8af0`, holding every per-row selected sense (2-bit codes), exact probability-score digests, source hashes and original receipt hash. It is **lossless in replay only with the frozen benchmark**, not a standalone copy of the full JSON. `audit.py` regenerates the exact original canonical JSON, verifies the full original and compressed hashes, checks source, labels, splits, all per-row scores/choices and aggregate arithmetic. Corrupted artifacts are rejected.

**Focused local qualification:** 11 model + 4 bridge + 7 WSD002 auditor + 15 WSD001 router + 9 EXP012 source-neutral fusion + 15 EXP012 experimental/auditor = **61/61 PASS**, 0 failures, errors or skips; exact CPU affinity `0,1`. Rechecked original EXP012 archived 123 per-arm predictions and new WSD002 archived 900 decisions. No full repository regression test, hosted CI run or release qualification claimed.

```bash
PYTHONPATH=src:. taskset -c 0,1 python -m unittest discover \
    -s tests -p test_learned_gate.py -v
PYTHONPATH=src:. taskset -c 0,1 python -m unittest discover \
    -s tests -p test_selection_bridge.py -v
PYTHONPATH=src:.:experiments/learned_sense_gate taskset -c 0,1 \
    python -m unittest discover -s experiments/learned_sense_gate -p test_audit.py -v
PYTHONPATH=src:.:experiments/learned_sense_gate taskset -c 0,1 \
    python experiments/learned_sense_gate/audit.py \
    experiments/learned_sense_gate/receipt_WSD002.packed.json
```

## Next actions (not completed)
A real Swedish benchmark needs rights-cleared independently annotated multiple-sense examples, distinct word-family/document/source holdouts, genuine dependency/POS and trained contextual-model signals, reliability recalibration and a separately evaluated synonym correctness model. The six exploratory failures of EXP012 (e.g. `bilade genom Tyskland`) remain unresolved without external providers. A positive synthetic coverage result does not justify deployment or replacement of original text.
