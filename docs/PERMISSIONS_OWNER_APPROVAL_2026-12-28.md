# Owner permission approval — 2026-12-28

The source branch records owner approval dated 2026-12-28 for the following uses of
the CoDeRooMor v.01 (TOK-D001) material already admitted for
EXP063 evaluation, where the use was previously ungranted:

- **EXP008** — baseline, supervised and neural *evaluation* on the
  admitted gold, and the Sparv teacher comparison (H1), subject to
  the strict cohort floor, lexical coverage audit and independent
  verification of model/gold provenance required by the protocol.
- **EXP067** — validation calibration and test evaluation of the
  unknown-span arm, subject to its own promotion gates.
- **EXP068** — fresh held-out confirmation *evaluation* only, when
  a complete reviewed exposure inventory and newly admitted
  evidence exist (see below).

Scope limits (unchanged from the 2026-12-22 decision):

- Private local handling only; originals and row-level derivatives
  stay outside Git and are deleted after verification, with the
  deletion recorded.
- Aggregate metrics and reproducibility metadata only in this
  repository; no publisher rows, no training-data release, no
  provider disclosure, no publication of individual rows.
- This approval does not waive the EXP068 exposure rule: the
  fresh confirmation is still blocked because 1,514 of 4,302 fresh
  validation+test surfaces (846 in fresh test alone) were already
  exposed in the EXP063 validation/test sets
  (`experiments/real_swedish/EXP068_FEASIBILITY.md`). No salt
  retries. Approval alone does not make the attempt admissible.
- The Sparv teacher comparison additionally needs the Sparv
  environment (TOK-D014) verified independently. The later fixture
  checks demonstrated execution only.
- EXP067's historical result stands: the derivation guard failed
  on test, so unknown spans remain opt-in; this approval permits
  a future re-evaluation, not a default change.

This historical scope summary does not independently authenticate the
decision, approve new training or establish retroactive permission.
Verify the decision, original bytes, receipts, exact scope and retention
obligations before any further use. EXP063 remains on hold.
