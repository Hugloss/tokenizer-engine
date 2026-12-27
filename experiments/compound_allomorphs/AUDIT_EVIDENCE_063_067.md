# EXP063 / EXP067 receipt audit evidence

Independent re-verification 2026-12-27 against the private
receipts (the integration that published the aggregate results
did not replay the real-data runs). Auditors recompute every
aggregate from per-row predictions; no publisher rows are
reproduced here.

| Receipt | SHA-256 | Auditor | Result |
| --- | --- | --- | --- |
| EXP063 test receipt | `15d0710ed57179c4c670181a176a89f42e2b5f27efb789b0d4fe1bb3db1cd289` | `audit_exp063.py` | PASS — all 7 arms + diagnostic recompute exactly; paired bootstrap CIs, error census partition, derivation guard, 100% round trips |
| EXP067 test receipt | `e5346c55f3c95c24f6f412abcafcdb99a47cd43704650e7e8e0c82829e24b499` | `audit_exp067.py` (new) | PASS — all 5 arms recompute exactly; paired CIs, recorded validation selection, 100% round trips |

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
