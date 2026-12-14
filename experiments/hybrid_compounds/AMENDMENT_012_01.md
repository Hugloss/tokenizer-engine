# EXP012 post-hoc correction amendment 01 — source-bound receipt reconciliation

**Frozen after the original model fits and original receipt were committed.** This is an evidence/report correction, **not** a refit, a test-set hyperparameter change, a model-quality claim or a rewrite of the archived completed observations.

A later EXP014 comparison flagged an apparent discrepancy: EXP012 prose said raw BPE512 adaptive 198→196, while EXP014 reported 198→194. To determine whether the models or code differed, independently retrieved the **original Git blob** `5a5eb213ccf9d5c1d65fb6514ee16b00dd20c063` (XZ SHA-256 `0c60508f6c1f06aa5e11fd70f0e9feece4d70edd5b1039a65b4367c420d1c572`) and reconstructed its **4,584** rows against the unchanged EXP008 fixture, with no training and no post-hoc row modification.

**Result:** the archived receipt's complete test totals, not the earlier narrative decomposition, are:
- BPE384: raw whole **215**, raw adaptive **211**, hybrid whole **222**, hybrid adaptive **218**.
- BPE512: raw whole **198**, raw adaptive **194**, hybrid whole **194**, hybrid adaptive **191**.
- Unigram384 and512: raw whole/adaptive **338/338**, hybrid whole/adaptive **336/336** (unequal realized raw/hybrid vocab).
- Original deterministic JSON reconstruction is exactly **1,380,384 UTF-8 bytes**, not the previous `1,383,250` narrative/verification number; original SHA-256 remains **`9bce600c2e23f77785f7ddeba0708fc9acb906117ee41be32587ff243c1d54ad`**. Packed archive remains **4,168 bytes** and is unchanged.

This is a **documentation and verification-metadata error**, not evidence of additional model gain or a changed learned tokenizer. EXP014 raw-training text SHA-256 exactly matches EXP012's raw training hash `d2551cc21d1345bf7fdab57f73ef38fc382ede334be322b094f7c3a46e076f30`, and all raw-trained `whole`/adaptive token counts across 191 validation+test rows × 4 family-cap arms agree on a per-word basis.

## Authorized corrective scope

1. Correct `RESULTS_012.md` BPE decomposition, explanatory text and original JSON byte length, while preserving all primary observed test numbers and caveats.
2. Correct `verification_012.json` original byte count and preserve immutable SHA values.
3. Add a check of the raw reconstruction length to the no-fitting auditor plus a focused regression test that tests the four frozen BPE decomposition totals. Do not touch the packed receipt, benchmark, fixture, prefit protocol, model training decisions or historical source hashes.
4. Update this PR's description after verifying newly checked-in auditor/test code. Preserve source/exact-checkout limitations: independent local unpacking/reconciliation succeeds but a complete clean GitHub checkout was not executed in this session.

No original publisher bytes, model checkpoints, CI training or extra experimental tuning.
