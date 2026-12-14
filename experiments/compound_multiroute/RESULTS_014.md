# EXP014 — Bounded multi-analysis, marker-free compound routing

**Status: provisional locally executed evaluation, not exact-GitHub-source replay.** Protocol committed first at [`a0db59a`](https://github.com/Hugloss/tokenizer-engine/commit/a0db59afe29b72b719847f12498a196dbf8a5208); benchmark source committed before fitting at [`b1977bc`](https://github.com/Hugloss/tokenizer-engine/commit/b1977bcf3d9f38252a781fe7c01d438158d988a1). This experiment reuses a **synthetic, authored Swedish-inspired** EXP008 fixture with shared lexeme families, **not real Swedish** morphology or general LM quality.

## New reusable implementation

- Standard-library-only `tokenizer_engine.compound_routing` exposes `route_word(word, splitter, encode, decode)` and `route_decision(decision, encode, decode)`, where the latter **reuses an already computed** `CompoundDecision` rather than repeating the lexical scan. Both provide the original complete lexical decision plus auditable ID alternatives, decode statuses, lexical-collision flags and encode/decode counters.
- Exact original UTF-8 bytes are reconstructed by **one ordinary decoder from ID streams alone**; no boundary markers, sidecar or irreversible normalization. An invalid shorter route is rejected, and an invalid whole-word decoder fails closed. Whole-word wins ties.
- **Conservative by default:** known dictionary words are never forced into smaller components, even when that misses legitimate compounds. Explicit opt-out is a *sensitivity control*, not a safe semantic classifier.
- Candidate surfaces encoded once per route via a local cache; strictly dominated candidates skip decoding. The method is a bounded reranking of the caller-provided top-k lexical alternatives, **not a proof of globally minimal token count**.
- A constructed adversarial test shows that lexical top-1 can be longer than a lower-ranked split (6 vs 2 example toy IDs), but this is an engineered capability check, not a population statistic.

## Controlled synthetic benchmark

Four **raw whole-word-trained** SentencePiece 0.2.1 models (not hybrid-trained): BPE/Unigram × requested 384/512 pieces, original EXP011 training flags, 1,013 original training entries / 11,366 original UTF-8 bytes. 122 training, 98 validation, **93 test word forms**. Models all use the same test cohort; no test-informed training settings, no boundary-marker tokens. All held-out complete compound word forms absent from the source lexicon, but **root/lemma/source independence is not established**.

| Model | Actual vocab | Test whole | Top-1 routing | Top-8 routing | Top-8 extra saving over top-1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| BPE 384 | 384 | 215 | **211** | **211** | **0** |
| BPE 512 | 512 | 198 | **194** | **194** | **0** |
| Unigram 384 | 379 | 338 | 338 | 338 | **0** |
| Unigram 512 | 379 | 338 | 338 | 338 | **0** |

Both BPE arms improve 4/93 words by one token each; the other 89 tie. The four winning examples are **skogskarta, fartskarta, väderskarta and arbetskarta**. All 93/93 words tie exactly between top-1 and top-8 in **every** model. Unigram has no savings. The BPE 384 and 512 differences are `-4/215 = -1.86%` and `-4/198 = -2.02%` respectively; because the route takes a minimum with the same model's whole-word encoding, non-regression is guaranteed and is **not evidence of a learned algorithmic quality gain**.

Validation, without selecting arms: BPE384 whole 234 → 232, BPE512 219 → 218, Unigram384/512 348 → 348. In both BPE models, the four test improvements are 2-part linked compounds. No 3-part class or unknown-language benefit is established.

### Work and safety controls

- **764** evaluation records (191 validation+test forms × four fits), each evaluated by four policies (whole, protected top-1, protected top-8, unprotected top-8); the **3,056 chosen ID streams** were checked against an unmodified SentencePiece decoder. **0 mismatches** were observed.
- Observed top-8 routing required **659 encoder calls per model** for the 191 validation/test forms, versus 191 calls for plain whole-word encoding (**3.45× calls**, *not a wall-clock measurement*). Top-8 decoder calls were 196 per BPE model, and 191 per Unigram model. There were no rejected short candidate streams in the authored cohort.
- **Seven** previously known words among the 191 evaluation forms were conservatively protected in every model. No known-word-vs-compound collisions occurred in this particular cohort; such a collision is tested with a separate authored control. Unprotected top-8 did not improve the test totals over protected top-8 here.
- The router returns the precomputed lexical object, exact ID stream and candidate explanations for downstream consumers. The 11 focused tests include UTF-8/emoji/NUL, noncompositional decoder rejection, forged lexical offsets, duplicate alternative deduplication, infinite-generator admission bounding and conservative known-word behavior.

## Local verification and important source limitation

Local Python **3.13.5**, `sentencepiece==0.2.1`, CPU affinity exactly **[0,1]**. **Four** model fits per completed benchmark execution; four full benchmark executions (16 fits) and two separately probed BPE512 fits completed. **13/13 focused tests passed** (11 routing, 2 model identity) with zero failures/errors/skips. Three earlier local receipts were preserved separately; all four benchmark runs gave the same token counts. The post-amendment final full original **254,260-byte JSON receipt** contains all 764 rows and four model fingerprints. Its SHA-256 is `f8b9e5c7673989c54d62c383ae4e550f5963177029f359a123c2314cf2161f74`; the compressed local XZ counterpart is 5,800 bytes, SHA-256 `3c118c6b2b2301d5d900357afd28de9c19da502e7468c3b960d03368653b6290`. Full original bytes were **not committed to GitHub**; use the benchmark to produce a fresh, separately named receipt.

**Crucial qualification:** the run was executed from a manually reconstructed *semantically matching* local repository source subset, **not a clean checkout of this branch**. The unchanged EXP008 fixture is byte-identical to the published source (SHA-256 `3eb694f4f1a9a0230986efd0181d08eb65bca6488adb2e448136aabd17822246`), and the main trainer gives the same raw BPE/Unigram 215/198/338 test baselines seen in prior work. However, the local `compounds.py` and `compound_routing.py` **do not match the remote source files byte for byte**; local comments/docstrings differ, and a clean-branch test/replay was not performed. These results must remain **provisional** until clean-source tests and receipt regeneration independently pass. No hosted Actions, complete repository suite, latency benchmark or causal LM were run.

Local original full receipt source SHA-256s:
- `src/tokenizer_engine/compounds.py`: `aaae2e2682903d5f8cd309af5a3bf25b764a8e1af6f7bbc7d42d792ea79957ac` (*manual reconstruction; not GitHub version*)
- `src/tokenizer_engine/compound_routing.py`: `01273d77816e9ed10a31255775e63ab5c6101b11fda2e306567bff9f5b3fef49` (*local version; not GitHub byte identity*)
- `experiments/compound_multiroute/benchmark.py`: `9176f903185f7cad0399d3ee4f536fa5a9e0cf717f460ed7eca9189e8e9f55fe`
- `experiments/compound_lattice/fixture.py`: `3eb694f4f1a9a0230986efd0181d08eb65bca6488adb2e448136aabd17822246`

## Interpretation and next gate

**Negative result preserved:** checking eight lexical segmentations adds no token saving over checking one on this cohort, while performing more encodings. Do **not** promote an unrestricted top-8 routing default on this evidence. The reusable inspectable API and deterministic fallback remain useful for experiments or consumers with independent compound evidence. Separately merged hybrid-training PR #13 reports a different **198→191** BPE512 comparison, not directly equivalent to this raw-model-only reranking.

Real-data gate remains blocked pending CoDeRooMor original-byte provenance, rights and annotation review: [data-index #446](https://github.com/Hugloss/data-index/issues/446), [data-acquisition #562](https://github.com/Hugloss/data-acquisition/issues/562). Require real Swedish/source-disjoint negatives and boundary labels, tokenizer fertility at equal capacity, exact reconstruction, inference latency, and causal next-byte bits per original UTF-8 byte before asserting a genuinely better generative tokenizer.

Replay after clean checkout (requires optional SentencePiece):

```bash
PYTHONPATH=src taskset -c 0,1 python -m unittest discover -s tests -p test_compound_routing.py -v
PYTHONPATH=src:experiments/compound_multiroute taskset -c 0,1 python -m unittest discover -s experiments/compound_multiroute -p test_model_identity.py -v
PYTHONPATH=src taskset -c 0,1 python experiments/compound_multiroute/benchmark.py --output /tmp/exp014-new-receipt.json
```

## Post-hoc AMENDMENT_014_01: model fingerprint correctness

[The amendment](AMENDMENT_014_01.md) was frozen at commit `e6a1fb94d8043d9725cbe09b4b5c62358e1af161` **after the original compound token benchmark**, before the extra model-identity diagnostic. It does not change any original token test groups or training flags.

Two new BPE512 local fits with byte-identical training text/options in **different temporary paths** produced different raw `.model` SHA-256 values, `e38cf45ff4ad3c352f70d286bbf0b190411a001ef441ec179a76b1174e8742a2` and `dea360123fc4946c349847d31e303ae3201d681111164f65f76944bfaf7b1d7b`. However, all 512 ordered pieces, scores and types matched. Inspecting the protobuf showed different `trainer_spec.input` and `trainer_spec.model_prefix` path fields. Clearing **only** those two metadata fields and deterministically serializing produced the **same canonical SHA-256** `58b046ecac73c7519ac9619915c378a59dafc894ef68a1be91b44f9dd4441f47` for both. This is path-metadata identity for those two fits, **not a blanket determinism proof**.

The post-amendment four-model benchmark retains *both* raw model hash and this additional path-insensitive fingerprint:

| Family | Cap | Actual vocab | Path-insensitive model SHA-256 |
| --- | ---: | ---: | --- |
| BPE | 384 | 384 | `a25174e0d87171f67ace679071d29ea9a6368954346f24ac3feb989479740eed` |
| BPE | 512 | 512 | `58b046ecac73c7519ac9619915c378a59dafc894ef68a1be91b44f9dd4441f47` |
| Unigram | 384 | 379 | `657c12d54acdfd7e0ccfe1bf2910c07dac68edb6605d70c2ac0623d2dfe6eac1` |
| Unigram | 512 | 379 | `657c12d54acdfd7e0ccfe1bf2910c07dac68edb6605d70c2ac0623d2dfe6eac1` |

The identical realized Unigram configurations at both requested caps have identical path-insensitive fingerprints. Focused 2/2 protobuf mutation controls passed locally: changing just paths leaves the canonical hash unchanged, changing a learned piece changes it.

### Cross-study reconciliation — resolved as documentation error

The original EXP012 narrative claimed raw BPE512 **198→196** while this EXP014 run reported **198→194**. Independent inspection of the **original archived 4,584-row EXP012 receipt** establishes that its *actual* raw BPE512 result is also **198→194**. All **764** paired raw-whole/raw-adaptive per-word observations across 191 validation/test forms and four model-cap arms agree between EXP012 and EXP014, and the raw training text SHA-256 matches exactly: `d2551cc21d1345bf7fdab57f73ef38fc382ede334be322b094f7c3a46e076f30`.

The earlier 196 figure was a mistaken hand-written decomposition, **not an experiment outcome**. The original source-anchored EXP012 receipt hash `9bce600c2e23f77785f7ddeba0708fc9acb906117ee41be32587ff243c1d54ad` and primary hybrid BPE512 **198→191 (−3.54%)** result are unchanged. The full correction, hashes, unchanged negative findings and caveats are in [RECONCILIATION_014_02.md](RECONCILIATION_014_02.md) and merged [EXP012 amendment](../hybrid_compounds/AMENDMENT_012_01.md). **This resolves only the cross-study documentation discrepancy**; EXP014 still needs an exact clean-source replay before its whole experimental result is qualified as reproducible.
