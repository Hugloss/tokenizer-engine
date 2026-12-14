# WSD005 Amendment 02 — empirical source split overlap

**Observed:** after reconciling the published string-label and
`word.location` schemas, a full original-byte audit of all three
publisher files passed SHA, label balance, Unicode offsets, and count checks,
but `audit_splits` rejected a **dev/test exact sentence-pair reuse**.

This result was discovered **before any contextual model training, choice of
cutoff, benchmark prediction or held-out accuracy calculation**. It is not
grounds to relabel, delete, or silently filter the publisher's test examples.

## Additional preregistered split qualification

1. Measure *all* overlaps across publisher train/dev/test with source-pinned
   context+focus span identities, without printing original sentences.
2. Count both orientation-preserving and swapped-first/second duplicates;
   the binary same-sense task is symmetric, so swapping sides must not evade
   the leakage guard.
3. Record duplicate identities only as irreversible SHA-256 digests and
   source-local line IDs. Count label disagreements between shared pairs,
   repeated pairs within a split and surface overlap separately.
4. The default `audit_splits` remains fail-closed on cross-split duplicate
   pairs. An explicit `allow_known_overlap=True` diagnostic mode may
   return a flagged inventory for source-readiness reporting **only**;
   it must never attest an unqualified leakage-free test metric.
5. Freeze a clean-test eligibility manifest from test pairs **not seen in
   train or dev**, with original source row IDs and denominators before any
   fitting. Do not mix full-test and filtered-test accuracy claims.
6. Continue to report the original publisher-wide row count and every
   exclusion. Do not fit on dev/test or use test labels to choose a model.
7. No semantic accuracy metrics can be asserted from this source audit alone.

The initial failure was at the real-source split audit, *not* at the
word-sense model. All original file hashes and archived failure receipts
remain part of WSD005 history. Source bytes are public and **not committed**.
