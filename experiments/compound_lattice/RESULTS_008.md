# EXP008 — Reversible compound lattice and Swedish-style linking morphemes

**Completed 2026-12-14.** No trained tokenizer or causal language model was used. This is a fixed synthetic engineering diagnosis on authored Swedish-inspired word forms. The held-out labels are authored, **not an independent gold-standard Swedish benchmark**.

## Protocol and source

- [Protocol](PROTOCOL_008.md) committed at [`f758498`](https://github.com/Hugloss/tokenizer-engine/commit/f758498ae7c8fcb3c278fab3e9e3e1359f03df78) **before running any EXP008 comparisons**.
- Exact evaluated source commit [`e252ed7`](https://github.com/Hugloss/tokenizer-engine/commit/e252ed735fcbd8bf2be6077f206147307d63ae79), with independent SHA-256s retained in original receipt. Auditing source, fixture and benchmark fails closed on changed bytes.
- Source in `src/tokenizer_engine/compounds.py` has **no external dependency**. It is an optional lexical **compound analyzer / pretokenizer** rather than a learned subword language model. Existing APIs and EXP005–EXP007 receipts are unchanged.
- Complete-word forms are not included in the caller-supplied 37-word weighted lexicon, except 13 known single-word controls. Each lexeme weight is deterministically **authored**, not estimated from a Swedish corpus.
- Authored forms are partitioned by a stable hash into **122 train, 98 validation, 93 test = 313** unique words. No parameters or weights were trained. The six methods use the *same* lexicon and predetermined additive weights; only eligible lexical transitions differ.
- 6 methods × 313 words = **1,878** original per-row prediction receipts. Exactly two local CPU-affinity cores `[0,1]`, Python 3.13.5. Timing comparisons are not controlled and **no speedup is claimed**.

## Held-out test (n=93)

| Method | Exact boundaries | Exact lexemes | Micro boundary F1 ↑ | UTF-8 round trips |
| --- | ---: | ---: | ---: | ---: |
| No split | 2/93 (2.15%) | 2/93 | 0.0000 | 93/93 |
| Longest exact greedy | 47/93 (50.54%) | 47/93 | 0.6537 | 93/93 |
| Exact dictionary DP, no linkers | 47/93 (50.54%) | 47/93 | 0.6537 | 93/93 |
| Dictionary DP + nonfinal `-s-` | 87/93 (93.55%) | 87/93 | 0.9778 | 93/93 |
| **Dictionary DP + `-s-` and `-e + s` elision** | **93/93 (100%)** | **93/93** | **1.0000** | **93/93** |
| Same model also admitting optional `-e-` linker | 93/93 (100%) | 93/93 | 1.0000 | 93/93 |

The exact dictionary DP ties the greedy baseline on this fixture: **no gain from DP alone is demonstrated.** The measurable increase is specifically the productive authored linking transitions.

### Per-category test observations

| Construction | Test forms | Exact-only DP | + `-s-` | + `-s-` and elision |
| --- | ---: | ---: | ---: | ---: |
| Two-part direct concatenation | 23 | 23 | 23 | 23 |
| Three-part direct concatenation | 22 | 22 | 22 | 22 |
| Two-part `-s-` linking | 15 | 0 | 15 | 15 |
| Three-part `-s-` linking | 25 | 0 | 25 | 25 |
| Final-`e` deletion plus `-s-` | 6 | 0 | 0 | 6 |
| Known simplex (negative controls) | 2 | 2 | 2 | 2 |
| **Total** | **93** | **47** | **87** | **93** |

*The test has only two known-simplex negatives.* Consequently zero observed false splits (0/2) is **not** meaningful evidence of a safe false-positive rate in natural text. Larger separate negatives and ambiguous lexical controls are required before promotion.

The `-e-` linker ablation produced **no improvement** on the held-out fixture (93/93 versus 93/93). Preserve the neutral result. No LM loss, token-count efficiency, memory, or generative quality benchmark was run.

## Implementation and mathematical controls

- The caller supplies word-form frequencies; the module creates a prefix-trie and enumerates exact candidate edges, optionally including nonfinal `-s-`, optional `-e-`, and final-`e` elision plus `-s-`.
- N-best path extraction uses additive dynamic programming with state `(position, component_count)` and top-k truncation per state. An independent exhaustive tiny-lexicon enumeration was checked against ranked scores and recovered lexical paths, including ambiguous alternatives.
- `CompoundPiece` carries literal contiguous surface, underlying lexeme, Unicode-codepoint positions, UTF-8 byte offsets, linker/edit metadata. For `skogsväg`, `skogs` is the recorded first surface while `skog` is the lexical identity; the `s` is **never silently discarded**.
- `CompoundTokenizer.analyze(word, top_k=...)` keeps alternative analyses and a safe unknown fallback when evidence is weak; input dimensions, invalid Unicode scalars, invalid frequencies, dangling linkers, and ambiguous whole-word cases are checked. The word is not normalized, meaning case and original bytes remain unchanged.

## Complete evidence and replay

The full original source-anchored JSON receipt is **588,075 bytes** (SHA-256 `2ed4a04702fd5054da688e9abe11115a6b2ceaa92892116c4c5dda4a3c10972f`). Instead of checking in redundant per-row fixture strings, the repository contains a losslessly **reconstructable** `receipt_008.packed.json.xz` (**5,760 bytes**, SHA-256 `707830a5c417555419f516ada598e0dc402dc582c5e0a90a7bda4f55d05d1497`). The independent `audit.py` recreates every original JSON field from the frozen deterministic fixture and packed per-row output, verifies the **exact original raw JSON SHA-256**, and independently reconciles every prediction and metric.

```bash
PYTHONPATH=src:experiments/compound_lattice taskset -c 0,1 \
  python -m unittest discover -s tests -p 'test_compounds.py' -v

PYTHONPATH=src:experiments/compound_lattice taskset -c 0,1 \
  python -m unittest discover -s experiments/compound_lattice -p 'test_*.py' -v

PYTHONPATH=src:experiments/compound_lattice taskset -c 0,1 \
  python experiments/compound_lattice/audit.py

# To regenerate fresh evidence; do not overwrite the archived original:
PYTHONPATH=src:experiments/compound_lattice taskset -c 0,1 \
  python experiments/compound_lattice/benchmark.py \
  --source-commit e252ed735fcbd8bf2be6077f206147307d63ae79 \
  --output /tmp/exp008-replay.json
```

**17/17 focused local tests passed:** 8 standalone mathematical/UTF-8 tests, 4 source-fixture tests, 5 independent receipt corruption/audit tests. Zero failures, errors or skips. Full repository suite **not run** and no hosted GitHub Actions training.

## What is and is not established

**Established:** a task-neutral, reversible dictionary-lattice API handles the authored linker and elision patterns; inclusion of productive transformations raises held-out exact test coverage from 47/93 to 93/93 with identical lexicon and score policy. The DP itself is not demonstrated to outperform a greedy lexical baseline here; a simple handcrafted linker-aware greedy baseline is still an important future control.

**Not established:** whether the rules improve unseen natural Swedish compound boundaries, whether frequency-weighted scoring is calibrated, whether false-positive splits are rare, whether productive morphology is linguistically exhaustive, or whether the approach improves BPE/Unigram, token fertility, or causal next-byte bits-per-byte. In particular, this is **not a better generative tokenizer yet**.

### Next qualification gates

1. Larger preregistered ambiguity and simplex/false-positive test with adversarial distractor lexemes, alternate stems and out-of-vocabulary words.
2. External Swedish lexical sources with independently checked corpus/annotation rights and strict lemma/source-disjoint splits. `+`, `|`, parenthetical inflection and morphological letter changes are **different kinds of annotation** and must not be flattened indiscriminately.
3. Integrate with a genuine trained BPE/Unigram candidate in an optional adapter, evaluate at matched vocabulary and model parameter budgets, compare UTF-8 reversibility, token fertility, held-out **causal bits per byte** and runtime/cost. The library should not import `classification-engine`.
