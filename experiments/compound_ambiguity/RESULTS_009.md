# EXP009 — Adversarial lexical ambiguity and conservative abstention

**Complete synthetic analysis, 2026-12-14. No model promotion.** The added `CompoundTokenizer.decide()` API provides an explicit abstention decision on competing known-whole and multi-constituent analyses. **It does not improve overall exact accuracy** on the authored fixture; it reduces false splitting at the cost of recall and coverage.

## Provenance and frozen design

- Pre-evaluation [PROTOCOL_009.md](PROTOCOL_009.md) committed at [`675202f`](https://github.com/Hugloss/tokenizer-engine/commit/675202f65c081ce24acfba8d4d34ad14cdfaedef), before any fits or scoring.
- Evaluated source frozen at [`e865dde`](https://github.com/Hugloss/tokenizer-engine/commit/e865dde1e281fefe88d7ba01dcf21c590e5037d7). Source SHA-256 and exact original evidence SHA-256 are audited independently.
- **312 unique fictional words**, split into 104 train / 104 validation / 104 test. One exact lexical surface per row, disjoint full forms across splits, but **stem identities are reused across splits**. No actual model training or hyperparameter tuning.
- The 312 authored forms comprise 144 known-whole/candidate-compound collisions (72 annotated simplex intent and 72 annotated compound intent), 144 novel `-s-` compounds not entered in the complete-word lexicon, 12 known whole-only controls and 12 unmatched unknowns. Each cohort has 24 + 24 + 48 + 4 + 4.
- The source lexicon contains **180** weighted whole and constituent entries; component lexemes have intentionally high numeric weights to force the old ranker toward splitting ambiguous known words. These are not measured corpus frequencies.
- Both policies use the unchanged EXP008 DP scoring. The proposed conservative policy supplies no supervised labels and refuses to force a split when an exact known whole word also admits a recognized multi-part analysis. The old `analyze()` output and ranking are unmodified.
- CPU affinity `[0,1]`, Python 3.13.5, no hosted Actions, no trained weights or real Swedish dataset. No timing/speedup claim.

## Held-out test (n=104)

| Metric | Highest-scoring `analyze` | Conservative `decide().safe` |
| --- | ---: | ---: |
| Exact authored boundaries if abstentions are materialized as unsplit | 80/104 (76.92%) | 80/104 (76.92%) |
| Wrong forced splits on 24 intended-simplex collisions | **24** | **0** |
| Correct splits on 24 intended-compound collisions | **24** | **0** |
| Correctly split novel `-s-` compounds | **48/48** | **48/48** |
| Correct known whole-only controls | 4/4 | 4/4 |
| Correct unmatched unknowns (remain unsplit) | 4/4 | 4/4 |
| Explicitly abstained | 0 | **48/104** |
| Nonabstained coverage | 100% | **56/104 (53.85%)** |
| Selective accuracy on nonabstained forms | 80/104 (76.92%) | **56/56 (100%)** |
| Micro boundary F1 | 0.8571 | 0.8000 |
| Exact UTF-8 round trips | 104/104 | 104/104 |

Every one of the three deterministic 104-form cohorts has identical aggregate observations. These repeated cohorts are **not independent model seeds** and have shared lexemes. The conservative output is a safe unsplit surface, **not an assertion that all abstained words are morphologically simple**. It catches all constructed collisions but loses all 24 test known-compound splits as a result. The baseline’s overall exact score does **not** improve, and its micro-F1 becomes worse.

## What the library now exposes

```python
from tokenizer_engine.compounds import CompoundTokenizer

model = CompoundTokenizer({"skog": 1000, "väg": 1000, "skogsväg": 1})
decision = model.decide("skogsväg", top_k=3)
assert decision.abstained
assert decision.reason == "whole_word_vs_compound"
assert decision.safe.verify_round_trip()
assert not decision.safe.is_compound
assert decision.suggested.is_compound  # original score ranking unchanged
assert decision.whole_word is not None
assert decision.competing_compound is not None
```

`CompoundDecision` carries a safe surface, unchanged score-ranked suggestion and alternatives, explicit whole-word and competing-compound evidence, a boolean abstention and a reason code. On an unambiguous novel `-s-` compound, it keeps the original segmentation. The API is task-neutral and standard-library-only; it does not claim calibrated probability or semantic understanding.

## Critical limitation discovered during review

The synthetic simplex/compound intent is assigned by **parity of the authored pseudostem indices**. The rule is *not supplied* to either compared lexical policy, which never trains on labels; nevertheless, **the indices are encoded in the visible fictional stems**, so a different trained model could potentially recover this artificial pattern. Therefore this fixture does **not** prove that arbitrary intent is information-theoretically unidentifiable from its string; no universal impossibility claim is justified. The data also reuses stem identities across train/validation/test and is not a realistic morphological generalization benchmark.

The correct general statement is narrower: absent independent lexical/semantic/contextual information about whether a particular recognized whole word should be treated as indivisible, **a lexical ranker's score alone is not a verified semantic decision**. `decide()` allows a consumer to defer rather than force one interpretation.

## Full evidence

- The original **246,755-byte** JSON receipt contains **624 per-row predictions** (2 arms × 312 words), full metrics, source identities and negative outcomes. Original SHA-256: `29f96744ebdeecda3435c4dbca4ce0976f15a594d04a7ab27b42f87e5c0b1e4b`.
- Its complete per-row evidence is committed losslessly as [`receipt_009.packed.json.xz`](receipt_009.packed.json.xz), just **1,856 bytes**, SHA-256 `adc280f78e6e768f00bb6b02fe22d88794e0f813610ad92a2b31ed8293dbe965`.
- [`audit.py`](audit.py) reconstructs the *exact original JSON bytes* from the frozen deterministic fixture and packed per-row outputs, verifies the original source/receipt SHA-256s, and independently recomputes all count/coverage/accuracy/F1/group statistics. Five corruption controls reject modified source, duplicate or omitted records, false authored labels, forced abstention changes and metric forgery.
- **23/23 focused local tests PASS**, 0 failures, errors or skips: 8 EXP008 core mathematical/UTF-8 tests, 6 `CompoundDecision` tests, 4 EXP009 fixture and invariants, 5 EXP009 independent evidence/audit tests. Exactly 2 CPU-affinity cores. **Full repository suite not run**.
- Replay (clean checkout, Python 3.11+):

  ```bash
  PYTHONPATH=src:experiments/compound_ambiguity taskset -c 0,1 \
    python -m unittest discover -s tests -p 'test_compound*.py' -v
  PYTHONPATH=src:experiments/compound_ambiguity taskset -c 0,1 \
    python -m unittest discover -s experiments/compound_ambiguity -p 'test_*.py' -v
  PYTHONPATH=src:experiments/compound_ambiguity taskset -c 0,1 \
    python experiments/compound_ambiguity/audit.py
  PYTHONPATH=src:experiments/compound_ambiguity taskset -c 0,1 \
    python experiments/compound_ambiguity/benchmark.py \
    --source-commit e865dde1e281fefe88d7ba01dcf21c590e5037d7 \
    --output /tmp/exp009-replay.json
  ```

## Next qualifying experiment

Find appropriately licensed, **independently annotated real Swedish compound forms** with gold vs weak-teacher boundaries and enforce dictionary/lemma/source disjointness. Add sentence-level context for ambiguous lexical collisions, prevent corpus leakage, and test conservative vs contextual selection. Only after that compare a compound-aware BPE/Unigram tokenizer with a matched-vocabulary baseline on actual **held-out causal next-byte bits-per-byte**, byte/token fertility, exact reversibility and compute costs. These experiments have not yet demonstrated better generative-AI tokenization.
