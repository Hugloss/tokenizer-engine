# Research ledger compatibility for CHARREF001 and WSD019→WSD020 archive

Source main `3e153f18dc7193bc49eeedbe27b9e1766e478842`, 2026-12-15. This quality fix is **no data,
no model training, no score rewrite**.

## Observed exact-checkout failure

The merged first-party `experiments/char_ngram_reference` directory
uses explicit `PROTOCOL_CHARREF001.md`,
`RESULTS_CHARREF001.md`, `RECEIPT_CHARREF001.json` and
`VERIFICATION_CHARREF001.json`. The current strict ledger only
recognizes `PROTOCOL_###.md` and `PROTOCOL_WSD###.md`,
so `--require-reviewed` raises
`expected one numbered frozen protocol` even though the source is
valid, documented and already merged. This was observed while
qualifying independently developed WSD020 source-exposure work.

Separately, [PR #102](https://github.com/Hugloss/tokenizer-engine/pull/102)
contains an immutable original, preregistered WSD019 source-exposure
measurement and a transparent **administrative-only** WSD020
alias after unrelated [PR #104](https://github.com/Hugloss/tokenizer-engine/pull/104)
merged with the label WSD019 for Unicode source-gap checks.
The original WSD019 protocol/receipt/source remain unchanged; the
canonical WSD020 protocol/receipt/result must be discoverable as a
**secondary family in the same directory**, not a second experiment.

## Frozen narrow repair

- Add only the well-defined alternate study-ID naming
  `CHARREF[0-9]{3}` to the protocol/result scanners; do NOT accept
  arbitrary alphabetic IDs, unsafe paths or unnumbered protocols.
- Accept an exact historical uppercase-singular
  `RECEIPT_<family>.json` alongside existing lowercase `receipt_`
  and uppercase-plural `RECEIPTS_` spellings, only if the family ID
  matches; near misses and backups must not qualify.
- Permit **exactly one reviewed administrative two-protocol
  compatibility** for canonical directory
  `experiments/swewic_lexical_exposure` with
  `PROTOCOL_WSD019.md`/ `PROTOCOL_WSD020.md` and corresponding
  result names. Preserve immutable **WSD019 as the primary original
  measured family**, with WSD020 as explicit secondary reference.
  Reject third protocols, missing original protocol, duplicate IDs
  or any unreviewed directory trying to use two primary protocols.
  No filename rewrite or second file walk.
- Add source-neutral tests for both valid original families, exactly
  matched receipts, documentation-only WSD020 secondary, generic
  attempts to insert a second protocol, bad CHARREF near misses and
  unchanged original EXP/WSD source collision invariants.
- Use one short branch-only Python 3.11 exact-checkout verification,
  then delete it before merging. No dataset, model, GPU or recurring CI.

This is inventory capability, not a model benchmark. Preserve all
negative/failed original research unchanged.
