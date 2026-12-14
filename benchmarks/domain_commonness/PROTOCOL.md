# Common-word retrieval stress cohort — frozen authored fixture

First authored **synthetic** activity/parts source, 2026-12-14. The author
constructed the cases and finalized the split before reporting the results;
there was no private SNI or supplier source and no attempt at real prediction.
This fixture is methodology/debugging evidence, not an independently collected
or prospectively held-out test. Do not fit on either validation file or tune to
its known outcomes and then claim generalization.

- TRAIN: train.jsonl; 8 records per domain, two per fictional class.
- VALIDATION: validation.jsonl; 12 per domain, including 2 underspecified
  abstention controls and hard unseen compounds/synonyms.
- Splits: disjoint authored record IDs, pseudo-source groups and exact text.
- Method: word-spans from sense_fusion, document frequency fitted on the
  relevant TRAIN domain only, no supervised label-frequency weighting, no
  vocabulary stemming or semantic expansion.
- Case policy: Swedish activity casefolds; technical parts retains case.
- Fixed baselines: uniform word overlap vs smoothed nonnegative IDF overlap;
  per-label maximum over training examples, with zero/margin tie abstention.
- Metrics: exact correctness, clear Top-1/coverage, class macro Top-1,
  abstention and failure type. Every negative case remains in denominator.
- Runtime: standard library, no GPU, no hosted CI, no pretrained weights.

SHA-256 source identities (UTF-8 LF):

- TRAIN: 03cf3d1d0b69ef30989b92a1b83e29b05eab242a1e60977075608a67d2a8bc7f
- VALIDATION: 14ce87ac85e7a4d63dac86b9e28e08c6653558d67dc57e046518a1471b269e1a

Observed diagnostic: each domain uniform 9/12 (75.0%), IDF 10/12 (83.3%).
Unseen compound and synonym failures persist for both; neither method
achieves 100%. This dataset was authored to probe that specific boilerplate
failure; its gain is a synthetic illustration, not an unbiased model uplift.
