# EXP063 / EXP067 receipt audit evidence

The branch records the following historical checks on private receipts
on 2026-12-27. The current review used synthetic tests only. Recomputing
stored metrics checks internal consistency. It cannot independently
establish source permission, validation provenance or held-out status.

| Receipt | Auditor | Previously reported result |
| --- | --- | --- |
| EXP063 test | `audit_exp063.py` | Seven arms and the diagnostic recomputed, with paired intervals and round trips |
| EXP067 test | `audit_exp067.py` | Five arms and paired intervals recomputed, with recorded selection and round trips |

The auditors also reject corrupted copies (metric mutation,
paired-CI mutation, promotion-flag flip, missing selection) in
`test_exp063_runner.py` / `test_exp067_runner.py`.

## Standing caveats (from the integration review)

- EXP063's root-disjoint diagnostic filters surface-test rows
  while retaining the original training lexicon; it cannot
  establish unseen-root transfer.
- The CoDeRooMor approval is limited to EXP063 evaluation.
  Separate use permissions and receipt checks are required
  before further real-data work, including any training.
- EXP067 constituent-evidence and derivation controls should
  be tested on authored fixtures first.
