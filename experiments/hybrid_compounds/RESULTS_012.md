# EXP012 — Hybrid training and adaptive marker-free compound tokenization

**Completed 2026-12-14.** Eight small SentencePiece models trained. On a 93-form authored, Swedish-inspired synthetic holdout, **BPE with 512 vocabulary pieces uses 191 versus 198 tokens**, a **3.54% relative reduction**. It is the first positive *whole-word-baseline token-fertility* result in EXP010–EXP012. BPE384 regresses, and Unigram's tiny gains occur at unequal realized vocabulary sizes. No real Swedish, word-semantics or causal language-model bits-per-byte gain has been established.

## Provenance and reproducibility

- [Frozen protocol](PROTOCOL_012.md) committed at [`7f920db`](https://github.com/Hugloss/tokenizer-engine/commit/7f920dbf6bf3ae0ade4057d641fd95d63bc3ae8d) **before fitting**.
- [Frozen benchmark source](benchmark.py) and [five pre-fit controls](test_experiment.py) committed at [`2c56d85`](https://github.com/Hugloss/tokenizer-engine/commit/2c56d855baaef83ef9c473083d1ad61e18c2d3ca), each source Git blob matching local tests byte-for-byte before fitting. The experiment reuses frozen EXP011 trainer/UTF-8 helpers rather than duplicating their implementation.
- Unchanged 122 train / 98 validation / 93 test authored wordforms from EXP008. Complete forms are disjoint between splits, but constituent lexemes **recur across splits**. The caller lexicon has 37 synthetic weighted entries; this is a recombination experiment, **not dictionary/lemma-disjoint Swedish evaluation**.
- **8 fits:** SentencePiece0.2.1, BPE/Unigram × requested caps384/512 × raw/hybrid. All use identity normalization, byte fallback, no dummy prefix, no boundary marker, deterministic fixed trainer flags, exactly two CPU affinity cores `[0,1]`, two numeric/trainer threads, no hosted training Actions.
- Both policies expose **1,013 original training words/lexemes containing 11,366 UTF-8 bytes**. Raw uses **1,013 whole-word lines**; hybrid preserves copies 0/2/4/6 whole and segments copies 1/3/5/7 with frozen EXP008 lexical surfaces, giving **1,785 lines** and **772 additional newline bytes**. Original text-byte exposure is matched; training *example count and segmentation supervision are not*. The fixed 50/50 ratio was preregistered; there was no test-based ratio tuning.
- Each trained model independently evaluates **whole**, **components** and **adaptive** routes for each validation/test word. The adaptive route chooses fewer token IDs (ties prefer whole). **All candidate IDs decode via one ordinary SentencePiece decoder to the exact original UTF-8 bytes**: no marker token, saved segmentation, token-side annotation, custom decoder or private corpus.

## Held-out test (93 words; all explicit costs counted)

| Family | Requested cap | Actual vocab (raw / hybrid) | Standard whole-word tokens | Hybrid + adaptive | Delta | Relative |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BPE | 384 | 384 / 384 | **215** | 218 | +3 | +1.40% regression |
| **BPE** | **512** | **512 / 512** | **198** | **191** | **−7** | **−3.54%** |
| Unigram | 384 | **379 / 371** | 338 | 336 | −2 | −0.59% |
| Unigram | 512 | **379 / 371** | 338 | 336 | −2 | −0.59% |

The BPE512 reduction reflects **7 words improved, 0 worsened and 86 unchanged** in the paired comparison. BPE384 reflects **4 improved, 7 worsened, 82 unchanged**. Unigram has unequal actual vocab budgets, so its −2 is not a matched-model-capacity win. The experimental holdout is small and authored; confidence/generalization to independent natural corpora has **not** been established.

### Decomposing training and inference (same frozen test words)

| Family | Cap | Raw-trained whole | Raw-trained adaptive | Hybrid-trained whole | Hybrid-trained adaptive |
| --- | ---: | ---: | ---: | ---: | ---: |
| BPE | 384 | 215 | 211 | 222 | 218 |
| **BPE** | **512** | **198** | **194** | **194** | **191** |
| Unigram | 384 | 338 | 338 | 336 | 336 |
| Unigram | 512 | 338 | 338 | 336 | 336 |

For BPE512, relative to standard 198 tokens, hybrid training alone gives **194** (−4) and its within-model adaptive routing saves **another 3** (194→191), totaling **−7 tokens**. The raw-trained model also benefits from adaptive routing (198→194, −4), showing that segmentation inference need not require changing weights. The adaptive **within-model** reduction is guaranteed by definition (minimum-of-two); its evaluation is informative about savings *size and distribution*, not about learning a novel theorem or proving superior language modeling. Inference requires two candidate encodings plus lexical segmentation, so runtime latency could worsen; **no speedup or latency benefit has been claimed**.

### Corrected decomposition from immutable original evidence

The values above were independently recomputed from the original **4,168-byte XZ receipt** on 2026-12-14, without retraining. The earlier narrative decomposition contained transcription mistakes (BPE384 raw adaptive 214 versus actual **211**, hybrid whole 219 versus actual **222**, and BPE512 raw adaptive 196 versus actual **194**). The archived source-bound 4,584 per-word observations, original SHA-256 and primary BPE512 **198→191** comparison were not changed.

For BPE384, hybrid training by itself **worsens 215→222 (+7)**; using that hybrid-trained model's adaptive route recovers four tokens (**222→218**) but remains three worse than the independent whole-word baseline. The raw-trained model's own adaptive route improves **215→211 (−4)**. BPE512's raw-trained adaptive route is **198→194 (−4)**, matching EXP014 on all compared words. See [post-hoc correction amendment](AMENDMENT_012_01.md) for precise source and audit evidence.

### Error, coverage and reconstruction controls

- **4,584/4,584 validation/test encoding streams** returned the original byte-exact word. All raw, hybrid, whole, component and adaptive routes succeeded.
- **Zero unknown-token outcomes** with SentencePiece byte fallback.
- Actual Unigram piece allocation is **379 raw versus 371 hybrid** at both requested caps; not comparable as equal actual parameter budgets. BPE realizes equal full caps.
- No model checkpoint is committed; individual serialized model SHA-256 fingerprints live in original fit receipts and have not been independently replayed to check byte-identical model artifacts.
- No causal language-model bits-per-byte (BPB), perplexity, downstream task quality, semantic compositional generalization, or real Swedish morphology accuracy was measured.

## Original evidence and tests

The original **1,380,384-byte** JSON receipt retains 8 exact fits, **4,584 complete per-word observations**, model fingerprints, original training text SHA-256s, grouped fertility metrics, signed paired gains/losses/ties and all zero-error round-trip controls. Original SHA-256: `9bce600c2e23f77785f7ddeba0708fc9acb906117ee41be32587ff243c1d54ad`.

A losslessly [reconstructable packed XZ receipt](receipt_012.packed.json.xz), **4,168 bytes**, SHA-256 `0c60508f6c1f06aa5e11fd70f0e9feece4d70edd5b1039a65b4367c420d1c572`, Git blob `5a5eb213ccf9d5c1d65fb6514ee16b00dd20c063`, is committed in this PR. It retains all fit metadata and ordered per-word values. The no-training [independent receipt auditor](audit.py) reconstructs the *exact original JSON bytes*, validates the frozen source/input hashes, all candidate and adaptive choices and all grouped and paired counts; [corruption controls](test_audit.py) reject modified metrics, sources, training bytes, model grids and illegal decisions.

**11/11 focused local controls pass** (five prefit plus six independent receipt/forgery tests), zero errors/failures/skips. The local auditor was implemented separately from the checked-in auditor but independently reconciled the same full receipt; a clean GitHub checkout should also run the checked-in auditor. Full repository suite **not run**.

Replay (requires optional `sentencepiece==0.2.1`):

```bash
PYTHONPATH=src:experiments/hybrid_compounds taskset -c 0,1 \
  python -m unittest discover -s experiments/hybrid_compounds -p 'test_*.py' -v
PYTHONPATH=src:experiments/hybrid_compounds taskset -c 0,1 \
  python experiments/hybrid_compounds/audit.py

# Refit to a new path only; preserve the original receipt:
PYTHONPATH=src:experiments/hybrid_compounds taskset -c 0,1 \
  python experiments/hybrid_compounds/benchmark.py \
  --source-commit 2c56d855baaef83ef9c473083d1ad61e18c2d3ca \
  --output /tmp/exp012-new-receipt.json
```

## Interpretation and next gate

**Established only on the authored fixture:** hybrid whole/component training combined with a reversible adaptive ID-stream selector reduces token count by **7/198 (3.54%) for BPE512**, while BPE384 worsens by 3 tokens, and Unigram results are capacity-confounded. The improvement is *very small*, evaluated on **93 related synthetic examples**, and should be treated as a research candidate rather than a production tokenizer win.

**Next study:** independently rights-verified, **real Swedish compounds and noncompounds**, with dictionary/lemma/corpus-source-disjoint holdouts, mixed sentence context, larger uncertainty-supported evaluation, matched actual vocabulary sizes, exact UTF-8 round trips, token counts, and **causal next-byte bits per original UTF-8 byte at matched model/compute budgets**. Also measure adaptive inference cost (two encodings plus segmentation) before promoting a latency-sensitive tokenizer. Preserve negative results and avoid replacing `tokenizer_engine` root imports or classification-domain code.
