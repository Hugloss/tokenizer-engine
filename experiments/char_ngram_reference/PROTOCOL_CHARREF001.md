# CHARREF001 — Character n-gram retrieval on fixed SNI/parts challenge

**Frozen before implementation/measurement:** 2026-12-15. **Main base:**
`3107df9b58e9284e15216eecae894aabe428707c`. First-party public input files are unchanged:

- `benchmarks/domain_commonness/train.jsonl`, SHA-256
  `03cf3d1d0b69ef30989b92a1b83e29b05eab242a1e60977075608a67d2a8bc7f`
- `benchmarks/domain_commonness/validation.jsonl`, SHA-256
  `14ce87ac85e7a4d63dac86b9e28e08c6653558d67dc57e046518a1471b269e1a`

These fixtures were originally authored for WORD001, and their entire
validation text/gold was previously visible to researchers. **This is
a retrospective model-diagnostic re-evaluation, NOT a new holdout.**

## Question and fixed baseline

Would the original literal TRAIN-IDF advantage over uniform word overlap
survive comparison with an unsupervised, label-agnostic **character n-gram
TF-IDF cosine** baseline, which can partially recognize unseen compounds?
Do not tune it from the validation examples or claim supervised SNI or
supplier classification improvement.

Fixed, fully specified reference:

1. For each original Unicode `\\w+` word span, pad with one literal
   ASCII space on either side. Use all within-word character n-grams of
   length exactly 3, 4 and 5, with a binary set per source description.
   No n-grams cross token or document boundaries; casefold only for the
   SNI-like domain, preserve exact case for spare-parts technical values.
2. Fit document frequency over **TRAIN** descriptions only, separately
   by domain. Weight n-gram `g` by
   `idf(g)=1+ln((N+1)/(df(g)+1))`. Unknown query n-grams use `df=0`
   for their own norm but cannot match an unseen training feature.
3. Compute L2 cosine similarity from the weighted binary vectors, one
   query versus each TRAIN description; score each label by its maximum
   TRAIN exemplar similarity.
4. Sort by descending cosine, then label for deterministic logging.
   Abstain on top score zero or top-two score difference ≤1e-12.
   No SNI codebook, learning algorithm, source-specific threshold,
   source labels in features or real trained model.

Fixed measures separately for SNI-inspired and spare-parts-inspired
validation (12 each): exact correctness including the 2 required
abstentions, clear Top-1, observed-class macro Top-1, clear coverage,
abstention accuracy and failures by existing phenomenon. Compare to
the historical WORD001 `idf` 10/12 in each domain, and report both
wins and regressions without cherry-picking. No hyperparameter search,
learned synonym expansion, self-training or validation-IDF fitting.

## Constraints and evidence status

The native Python standard library is sufficient; 2 CPU cores for
comparison consistency; original validation labels never enter fitting.
Check exact corpus hashes before reading rows; check fixed cross-split
group and label policies, all 24 rows in denominator, score determinism
across hash seeds. Keep all negative outcomes, including false-positive
predictions on underspecified descriptions. No heavy GitHub Actions,
private company descriptions, product identifiers or publisher originals.

This experiment is **not** the existing private SNI sklearn char_wb
classifier or spare-parts technical+SI supervised model. Those require
rights-cleared original datasets and separate same-cohort validation
before a genuine accuracy claim.
