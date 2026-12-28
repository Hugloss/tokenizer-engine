# Permission dispositions for issue #166

This is an aggregate review of the [recorded decision](../experiments/compound_allomorphs/ADMISSION_063.md),
the public historical reports and the [audit summary](../experiments/compound_allomorphs/AUDIT_EVIDENCE_063_067.md).
The original decision covers EXP063 evaluation alone. The later
[owner decision summary](PERMISSIONS_OWNER_APPROVAL_2026-12-28.md)
records conditional evaluation approval for EXP008, EXP067 and EXP068
and aggregate-only reporting within that scope. Its authority and
applicability to past work have not been independently verified. Do not
infer a training grant or retroactive coverage from evaluation approval.
A recomputed metric or an
acquisition receipt cannot grant permission. The review did not inspect
private decision files, rerun a real-data study or verify deletion.

| Use | Disposition | Next permissible step |
| --- | --- | --- |
| EXP063 evaluation | One historical evaluation reported within the recorded scope. Training, provider disclosure and individual row publication excluded. | Keep on hold. Resolve the handling record below before any new use. |
| EXP067 validation calibration and test evaluation | Later conditional evaluation approval recorded. Historical authority unverified. Historical aggregates remain provisional. | Use authored fixtures. Verify the specific approval for calibration and evaluation before any new gold run. |
| EXP067 aggregate reporting | A later summary permits aggregate-only reporting subject to its scope. Historical applicability unverified. | Preserve the historical report with its caveats. Resolve reporting rights before new publication. |
| EXP008 baseline, supervised v1/v2 and neural training | Separate training permission unverified. | Do not reuse the original data or fitted outputs. Obtain training permission and verify admission first. |
| EXP008 validation and test evaluation | Later conditional evaluation approval recorded. Historical authority unverified. | Require evaluation approval and a reviewed, unexposed cohort before scoring. |
| EXP008 aggregate reporting | A later summary permits aggregate-only reporting subject to its scope. Historical applicability unverified. | Preserve existing provisional and negative reports. Verify reporting rights before new publication. |
| EXP008 teacher H1 | Authored controls passed. No real-data teacher comparison authorized. | Verify model and gold provenance, independent use permission and the strict cohort floor. |
| EXP068 confirmation | Unrun. Earlier exposure conflicts with the fixed split. | Require newly admitted evidence and the full [confirmation gate](../experiments/real_swedish/AMENDMENT_068.md). |

## Responsible owners and retention

- The recorded EXP063 terms require restricted local handling and documented
  deletion of originals and row-level derivatives after verification. Completion
  is unverified. The data custodian must reconcile originals, derivatives and
  copies with the recorded decision and record disposition privately. No
  extension of retention or deletion authority is inferred for another study.
- The data-index owner maintains edition, selection and rights evidence.
  The data-acquisition owner verifies original bytes and external receipts.
  For every proposed use, check reviewed commit, canonical path and digest,
  matching original and receipt and independent authorization covering that
  use, including retention, deletion and reporting terms.
- The tokenizer-engine study owner must retain failed attempts and negative
  results separately where permitted, without publishing private evidence.
  No package defaults change. Use only authored fixtures while gates are open.
