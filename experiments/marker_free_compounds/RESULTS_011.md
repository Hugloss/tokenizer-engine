# EXP011 — Marker-free compositional BPE and Unigram on unseen authored compounds

**Completed 2026-12-14. Negative comparison with whole-word-trained reference; no model promotion.** All **eight** pre-registered SentencePiece model fits completed, and every concatenated ID stream decoded to its original exact UTF-8 bytes **without explicit boundary-marker IDs or saved cuts**. However, the separately component-trained models use more tokens than whole-word-trained references on held-out words.

## Source and controls

- Frozen preregistered [PROTOCOL_011.md](PROTOCOL_011.md), committed **before fitting** at [`8fa8879`](https://github.com/Hugloss/tokenizer-engine/commit/8fa8879d2fb7ebb4ac61f86fb5f481741d134813).
- Frozen executable [benchmark.py](benchmark.py) and [five pre-fit controls](test_experiment.py) committed **before fitting** at [`6ffe632`](https://github.com/Hugloss/tokenizer-engine/commit/6ffe6324fd5a0cfb8db87f04c1ba9cf8385e151c). Local `git hash-object` matched both public GitHub blobs exactly. Source SHA-256s retained in original receipt.
- Unchanged EXP008 authored synthetic fixture and lexical analyzer: **122 train, 98 validation, 93 test forms** with full wordforms disjoint but component identities reused (recombination, **not** lemma-disjoint Swedish generalization). The exact same 37-entry authored lexicon is available in both policies.
- Four requested `(family,cap)` configurations: `bpe` and `unigram`, 384 and 512; **two training policies** each = eight fits. SentencePiece 0.2.1, identity Unicode normalization, byte fallback, no dummy prefix, no user-defined symbols, same fixed trainer controls as EXP010, two CPU cores `[0,1]`, two trainer threads. Trained model binaries not committed; original model SHA-256 fingerprints recorded but not independently reproduced.
- The raw model sees eight copies of each whole training word plus 37 lexeme lines: **1,013 training lines**. The component model sees the same sequence of original training words transformed by a fixed EXP008 lexical splitter into literal contiguous component surface lines: **2,557 training lines**. Both contain **11,366 original UTF-8 word bytes**, but the component model pays **1,544 additional newline bytes** and receives the extra structural signal of the segmentation. No oracle test boundaries or original word-specific target labels are used.
- At inference the component model encodes each **predicted literal component** separately; the ID lists are concatenated with **zero delimiter IDs**, then the **single regular SentencePiece decoder** processes that concatenated stream. Exact original UTF-8 byte equality is mandatory. As a within-model control, the same component-trained model also encodes each *unsplit whole word*.

## Held-out token efficiency (n = 93 words)

| Family | Requested cap | Actual vocabulary (raw / components) | Raw whole-word tokens | Marker-free component tokens | Delta | Relative change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BPE | 384 | 384 / 384 | 215 | 234 | **+19** | **+8.84%** |
| BPE | 512 | 512 / 512 | 198 | 231 | **+33** | **+16.67%** |
| Unigram | 384 | **379 / 318** | 338 | 637 | **+299** | **+88.46%** |
| Unigram | 512 | **379 / 318** | 338 | 637 | **+299** | **+88.46%** |

**All 2,292 observed validation/test encodings** (raw, independent components and within-model unsplit controls) returned exact byte-round trips; **zero UNK tokens**. This compares *two separately trained models*, so it combines training-corpus and inference-segmentation effects. All 8 fits finished; no failed fits were discarded.

The Unigram experiments have **equal requested but unequal realized vocabulary size**: 379 baseline pieces and 318 component pieces at either requested cap. Those rows are not parameter/capacity matched. The BPE models each realize the full requested vocabulary.

### Within-model inference ablation (same component-trained tokenizer weights)

| Family | Requested cap | Encode unsplit whole word | Encode separate components | Difference | Improved / worse / unchanged words |
| --- | ---: | ---: | ---: | ---: | ---: |
| BPE | 384 | 240 | **234** | **−6** | 3 / 0 / 90 |
| BPE | 512 | 236 | **231** | **−5** | 3 / 0 / 90 |
| Unigram | 384 | 637 | 637 | 0 | 0 / 0 / 93 |
| Unigram | 512 | 637 | 637 | 0 | 0 / 0 / 93 |

This **small component-inference benefit** is genuinely within-model (the identical vocabulary and weights are reused), not a newly trained baseline. However, the BPE component-trained models are still **19 or 33 tokens worse** than the raw-trained references. It would be misleading to promote the −6 or −5 in isolation.

### Paired gains, losses and ties against whole-word-trained references

| Family | Cap | Words using fewer tokens | More tokens | Equal |
| --- | ---: | ---: | ---: | ---: |
| BPE | 384 | 8 | 31 | 54 |
| BPE | 512 | 8 | 45 | 40 |
| Unigram | 384 | 0 | 89 | 4 |
| Unigram | 512 | 0 | 89 | 4 |

For BPE at cap 384, the 15 two-part `-s-` linker words have aggregate **−8 tokens** (a local category improvement), and the six final-e elision words **−1**; however, three-part compounds consume more (+11 on direct three-part, +19 on linked three-part). The full held-out comparison is negative. Inferences about natural Swedish require much larger, independently sourced data.

## Original receipts and qualification

- The full original **633,674-byte JSON** retains **8 fits × 2 evaluation splits**, **2,292 per-word observations**, all paired category gains/losses/ties, strict byte-round-trip flags, model SHA-256 fingerprints, training text SHA-256s, model versions and CPU affinity. Original SHA-256: `5f7414a23f34374ddd05e517e7ea3d78595865ad02463009671c374ad482b821`.
- Its complete evidence is **losslessly reconstructable** from committed [`receipt_011.packed.json.xz`](receipt_011.packed.json.xz), **3,448 bytes**, SHA-256 `c85a70cdcab81db1a69600c2d12e7f061d912b24e2260d71bc713280c08fd99e`, Git blob `c0fb040c136677b76e6a694c39f262b58fb49d65`. The packed file contains all fit metadata and ordered per-word observations, not checkpoint weights.
- An [independent no-fitting auditor](audit.py) reconstructs the original byte-exact JSON and verifies frozen source digests, training data inputs, the complete fit grid, byte and segment counts, all cohort/group metrics and paired word-level arithmetic; [six corruption controls](test_audit.py) reject fake data. **11/11 focused local controls pass** (5 prefit and 6 evidence/forgery controls), zero failures/errors/skips; the local audit was implemented separately from the checked-in auditor but used the same original evidence and full independently reconciled grid. A clean-checkout replay of the committed auditor is recommended. Full repository suite **not run**, no hosted training Actions.
- Replay requires the optional experiment dependency `sentencepiece==0.2.1` (not loaded by `import tokenizer_engine`):

  ```bash
  python -m pip install sentencepiece==0.2.1
  PYTHONPATH=src:experiments/marker_free_compounds taskset -c 0,1 \
    python -m unittest discover -s experiments/marker_free_compounds -p 'test_*.py' -v
  PYTHONPATH=src:experiments/marker_free_compounds taskset -c 0,1 \
    python experiments/marker_free_compounds/audit.py

  # Generate a distinct raw receipt, never overwrite the completed evidence.
  PYTHONPATH=src:experiments/marker_free_compounds taskset -c 0,1 \
    python experiments/marker_free_compounds/benchmark.py \
    --source-commit 6ffe6324fd5a0cfb8db87f04c1ba9cf8385e151c \
    --output /tmp/exp011-new-receipt.json
  ```

## Interpretation and next hypothesis

EXP010 demonstrated the large **token cost of visible boundary markers**. EXP011 removes them successfully but shows that independently training only on constituent surfaces destroys useful whole-word merge opportunities, especially for three-part compounds. The natural next study is a **hybrid whole-word plus component training corpus at matched original UTF-8 byte exposure**, with within-model adaptive or fixed route selection, tested against the same whole-word-trained BPE/Unigram baselines. Both positives and negatives must be retained, and any token-count gain is only an efficiency result—not an autoregressive loss, semantic or generative model quality result.

No rights-cleared natural Swedish gold, source-/lemma-disjoint evaluation, matched causal next-byte bits-per-original-byte, or broader non-Swedish language comparison has been executed. **No production tokenizer promotion is justified.**
