# EXP016 — Shared immutable compound snapshots

**Scope:** task-neutral structural metadata, not a trained tokenizer. No model fits, real Swedish gold annotations, semantic prediction, model loss or token fertility were measured.

## Public API

`tokenizer_engine.compound_snapshot.prepare_compound(splitter, word)` calls the **existing** `CompoundTokenizer.decide(word, top_k=16)` exactly once and publishes a frozen `CompoundSnapshot`, containing:

- `decision` — the original complete lexical decision (including conservative unknown/whole-word protection, abstention, evidence and alternatives).
- `analyses` — the entire up-to-16 ranked hypotheses (all original Unicode codepoints and exact UTF-8 bytes retained).
- `word_sha256` — only the original UTF-8 string checksum, **not** lexicon/provenance or licensing proof.
- `analysis_top_k(k)` / `decision_top_k(k)` — no further analysis or rescans; all k-values are prefixes of **one identical full-width ranking**.

When consuming multiple top-k values or routing models for the same word, reuse the snapshot instead of invoking `decide` repeatedly. The optimized API deliberately **does not** replace legacy `analyze` or change previously frozen EXP008 output. `top_k` is capped at 16; the snapshot is per-word, with no persistent global cache.

## Controlled comparison

On the frozen EXP008 fixture: **313 synthetic Swedish-inspired wordforms**, **37 constructed lexemes**, exactly **three decisions per word** (k=1,3,8). Both arms produce **939 strictly equal `CompoundDecision` outputs** (entire dataclass), including ambiguity and no-split behavior. All 313 words' source byte reconstruction checked by the 7 focused tests. Repeated original `decide(word,k)` invokes 939 full lexical DPs; snapshot construction invokes 313, followed by slicing only.

Local Linux, Python3.13.5, 2 CPU-affinity cores [0,1], nine interleaved timing pairs:

| Implementation | Direct 3× decisions median | One snapshot + 3 slices median | Baseline / candidate | Interpretation |
| --- | ---: | ---: | ---: | --- |
| **Initial (retained)** | 24.147858 ms | **15.029642 ms** | **1.6067×** | repeated-decision reuse |
| Trial A: shared global UTF-8 offsets | 26.063791 ms | 21.657959 ms | 1.2034× | **regression** vs initial |
| Trial B: linear per-component validation | 23.780652 ms | 17.090335 ms | 1.3915× | still **regresses** vs initial |

Trial A and B were *not promoted*: source implementation reverts to the first, simpler, safer version. The two negative results remain recorded in [amendment 01](AMENDMENT_016_01.md) and [amendment 02](AMENDMENT_016_02.md), with distinct locally retained receipts.

**Important single-consumer negative:** when requesting only k=3 per word, the direct `decide` median was **10.316864 ms**, while `prepare_compound(...).decision_top_k(3)` took **15.013818 ms** on the same 313 forms and two cores (nine alternating runs; first snapshot reading was a 79 ms outlier). The snapshot is roughly **1.46× slower for one request** due extra validation and hashing. Do **not** use it to replace a single `decide`. This is a reuse optimization only for repeated consumers.

## Top-k numerical pathology captured, not silently 'fixed'

The original floating-point, finite-width dynamic program is not guaranteed to return a prefix-stable ranked list when rerun with different beam capacities. For instance, with lexemes `aaaaa:15`, `aaaaaa:16`, max parts=8, and `'a'*44`, k=2 and k=16 can produce different first segmentation boundaries even though scores tie numerically. A snapshot pins the original k=16 rank **once** for every downstream view; it does not claim that k=16 is a mathematically globally correct top-k ranking under real-number scoring. A separately versioned stable exact-rank algorithm would be required to change this behavior.

## Verification/provenance honesty

- **7/7 local focused snapshot tests PASS**, 0 failures/skips. They cover all 313 fixture forms against the original full-width `decide`, single-derivation instrumentation, collision abstention, 44-letter adversarial ranking, empty/emoji/NUL/Devanagari, immutable outputs, malformed word Unicode and forged-decider rejection.
- Exact GitHub byte identity independently confirmed for new `compound_snapshot.py` (Git blob `2afe1a751be5929baded16c95895c77513d60343`), focused test `3a748251afba046c667a5b494dafa3150c8b4110`, and benchmark `9033b40a365dce47c8e61b96c22a486651d83a21`.
- **Limit:** local `compounds.py` is a manually reconstructed source copy and **does not match** the exact GitHub source bytes. Its algorithm and frozen EXP008 fixture produced matching referenced outputs, but this is **not exact clean Git checkout verification**. Full repository suite and GitHub Actions were not run. Report all results as provisional local reproducibility evidence pending clean checkout. Experiment inputs were authored, not rights-cleared original publisher annotations.
- Original local receipts: `tokenizer_exp016_receipt_1.json` SHA-256 `2f85ada7285a568a91e379c50f173dccd392f8d823bbd87f391563960cf507a0`; trial A `tokenizer_exp016_receipt_2.json` SHA `56bcf9e8c133c07fb05a5dfd326343674a2b36e9ff4dd09700619f38d830dbfc`; trial B `tokenizer_exp016_receipt_3.json` SHA `ef095e4ccbb41a390bccea7118cbeecf42c886b83bce03ec29bf06349d193762`. Each contains all nine paired values, 2-core affinity, four source SHA-256s, model-free word counts and exact equivalence claim. They are **not committed to GitHub**; committed [benchmark](benchmark.py) can regenerate separately named receipts.
- This is a component operation reuse measurement, not end-to-end tokenizer speedup, causal language-model BPB gain, better morphological boundary F1 or real Swedish generalization.

## Promotion / next work

Treat this as a reusable experimental consumer API. Use only if several downstream tasks need different depths from **one** analyzed word. Consumer studies should compare counts, total time and caches at document-level; corpus-original rights remain blocked at data-index #446 / data-acquisition #562. Preserve the top-k ranking counterexample for a future separately scoped exact-ranking study.
