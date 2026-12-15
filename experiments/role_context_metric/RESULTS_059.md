# EXP059 — Dedicated role-conditioned contextual compatibility

[PR #111](https://github.com/Hugloss/tokenizer-engine/pull/111), preregistered d9479eca9384fc632b2d0fb145b1ca10162c6099, frozen source 75e03f885d671da4711af026ef91e23211b59b2d, opened before training. Research-only controlled cue-role study motivated by the EXP058 joint model's failures; not a direct same-test comparison to EXP058.

## Methods and qualification

408 first-party authored same-focus pairs, 34 families, train 192/16 families, dev 72/6, fresh test 144/12. Each family balanced 6 positive and 6 negative. New focus names disjoint from prior EXP057/058 held-out contextual focus names (prior receipt/metadata SHA pinned and checked). These focus words merely anchor stipulated scenario topics, not a normative claim of real lexical ambiguity. Shared cue vocabulary and co-designed generating templates deliberately expose related cue groups in training, new focus/combination contexts at test. Caller provides two role-annotated cue positions; supported/excluded roles are synthetic annotations, not automatically parsed from text. Rendering alternates before/after order ("vid X inte Y", "inte Y utan X", etc.). Both roles/positions available for controls as cue spans only, roles used only by role/signed role. Focus surfaces, family IDs and topic IDs not supplied to model. No real corpus, Swedish WSD/negation parser, semantic gold, sound recognition or classification-engine claim.

Train-only cue vocabulary 32 words; test-only unseen cue words yield zero vectors. All four learned arms share exact 513 parameters (64 × 8 shared embedding and one bias), bilinear dot metric scaled by sqrt(8), trained end-to-end binary cross-entropy and L2, Adam 120 epochs, DEV NLL checkpoint, 3 seeds, two cores/BLAS threads two. Bag discards order and polarity; order uses cue sequence slots; role uses annotated supported/excluded slots; signed_role uses opposite signed cue features and duplicate opposite block. Same initialization seeds and dimensions. Fixed direct signed overlap is threshold strictly positive, ties reject, no learned parameters or calibrated NLL. No test tuning, no default change.

## Results

| Arm | Mean fresh accuracy | Correct by seed (/144) | Mean NLL | FP / FN across seeds | Params |
|---|---:|---|---:|---:|---:|
| bag | 50.00% | [72, 72, 72] | 0.693147 | 166 / 50 | 513 |
| order | 58.10% | [83, 84, 84] | 0.718917 | 60 / 121 | 513 |
| exact_signed_overlap | 75.00% | [108, 108, 108] | not defined | 0 / 108 | no fit |
| role | 90.05% | [127, 130, 132] | 0.250194 | 0 / 43 | 513 |
| signed_role | 91.67% | [132, 132, 132] | 0.194128 | 24 / 12 | 513 |

Signed role reaches the exact input representation ceiling 132/144 (91.67%) in **all three seeds**, +41.67 percentage points over bag and +33.56 pp over order, +16.67 pp over exact signed overlap. Role concatenation has zero false accepts but more false rejects, 90.05% mean. These are controlled synthetic scenarios, not natural-language accuracy. Bag 50% is a mathematically forced result for these inputs (opposite labels share identical bag representation). Signed role vs bag matched params: 204 corrections /24 regressions (192 both correct, 12 both wrong) across repeated seeds, which are not independent samples.

| Phenomenon | Bag | Order | Exact signed overlap | Role | Signed role |
|---|---:|---:|---:|---:|---:|
| same_cues | 72/144 | 72/144 | 144/144 | 140/144 | 144/144 |
| paraphrase | 72/144 | 72/144 | 72/144 | 142/144 | 144/144 |
| mixed_template | 36/72 | 71/72 | 72/72 | 71/72 | 72/72 |
| test_oov | 36/72 | 36/72 | 36/72 | 36/72 | 36/72 |

Signed role perfectly classifies all 120 in-vocabulary fresh pairs at each seed, including novel cue substitutions with no exact overlap (144/144 across seeds). Exact signed overlap misses half the paraphrase pairs. This is evidence of supervised learning of related authored cue vocabulary under a controlled grammar, not general semantic embeddings. All errors are OOV candidate rows (24 per seed, both cues unknown). Their scores depend on bias, giving 24 false accepts and 12 false rejects aggregate; do not auto-accept unknowns. A post-hoc coverage observation: abstaining whenever either bank side is zero would select 120/144 (83.33%) and score 120/120 on the selected set at all seeds, but this was not preregistered as a policy or evaluated as calibrated uncertainty. It does not resolve any OOV case.

## Exact symmetric representation collision ceiling

| View | Distinct pair vectors | Mixed groups | Oracle max correct | Unavoidable errors |
|---|---:|---:|---:|---:|
| Bag | 40 | 40 | 72/144 | 72 |
| Order | 80 | 56 | 84/144 | 60 |
| Annotated role | 80 | 12 | 132/144 | 12 |
| Signed role | 80 | 12 | 132/144 | 12 |

Because the shared bilinear metric is symmetric, sort the two exact input vectors before grouping; maximum possible correct per group is majority count. All OOV candidate pairs lose support/absence evidence and form contradictory groups. Bounds are for archived inputs only, not a universal model ceiling. No inferred role extraction, real WSD or population claim. Focus-only task deliberately differs from EXP058's lexical pair task. Exact shared cue vocabulary makes this a limited mechanism check.

Future work: produce reliable source-bound supported/excluded cues from natural Swedish with validated negation, contrast and word-sense annotations; expand OOV-aware context embeddings; train/evaluate independent same-sense pairs before coupling with lexical fusion. Explicit role tags are a supplied feature and cannot be equated to an automatic semantic parser.

## Replay

From repository root, NumPy 2.3.5 / Python 3.12:

```sh
cd experiments/role_context_metric
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
PYTHONHASHSEED=0 taskset -c 0,1 python -m unittest -v test_experiment test_audit
PYTHONHASHSEED=123 taskset -c 0,1 python audit.py --replay
PYTHONHASHSEED=0 taskset -c 0,1 python experiment.py --out /tmp/exp059
```

All input metadata and seed receipts byte-identical across hash seeds. Exact raw INPUTS_059.json stored in deterministic gzip (mtime zero) with both compressed and original SHA256 verified; archive binds prior source focus evidence, inputs, model receipts and exact refit. 6 prefit tests and 11 including archive controls passed; no full package, optional neural suite or hosted CI. Exact repeat on measured environment only.
