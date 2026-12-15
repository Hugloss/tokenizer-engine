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

## Completed original and combined-source verification

[Initial exact-checkout #49480701957](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480701957)
FAILED with one new test whose curated evidence pointed at the
documented secondary WSD020 result. The inventory intentionally
required an original primary result only. A narrow, exact-directory
secondary allowance was added **only** for the independently
attested original WSD019 measurement and its WSD020 administrative
alias; arbitrary component results remain rejected.

[Next #49480899972](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480899972)
passed all 60 family tests twice but stopped at the live inventory
because independently merged CHARREF001 had no review entry.
A source-grounded editorial review was added, preserving its **10/12**
overall authored accuracy and the **0/2** missed ambiguity abstentions
in each domain.

[First combined-upstream #49481292640](https://github.com/Hugloss/tokenizer-engine/actions/runs/49481292640)
also passed all 60 tests under both hash seeds but the newly merged
CHARREF002 editorial entry lacked the strict `model_promoted`
field. Its source-grounded review was corrected to
`model_promoted=false` without changing the new source or the
original CHARREF002 result (12/12 authored full-denominator exact on
each domain, limited by posthoc ambiguity counterexamples).

The [final combined exact-checkout #49481367018](https://github.com/Hugloss/tokenizer-engine/actions/runs/49481367018)
**SUCCEEDED**: **60/60 original and new catalog tests** under each
hash seed 0 and 123, **78/78 reviewed study directories**, and the
selected standard-library suite **576/576**, zero failures/errors/
skips. Three optional PyTorch-dependent modules were **not run**.

This repair reads *only source paths/filenames* for the catalog; it
does not load training corpora, new publisher original sentences,
model checkpoints, protected learning bank data or semantic labels.
The branch-only CI workflow was **removed** after the green test run;
no recurring Actions workflow added.

## Final reconciled 79-study main qualification

The independent model and reference branches advanced main with
EXP058/059 and CHARREF002 source studies. Preserve their original
source, negative observations and existing review entries; add
independent CHARREF001/002 review entries with precise authored
abstention limitations. The first combined catalog failure due to
missing CHARREF002's `model_promoted=false` field was fixed before
acceptance without modifying model/results.

[Final current-main exact checkout #49481664848](https://github.com/Hugloss/tokenizer-engine/actions/runs/49481664848)
**SUCCEEDED**: old and new **60/60** strict ledger/family tests at
both hashseed 0 and 123, full **79/79 reviewed research directories**,
and the entire selected standard-library package suite **585/585**
with zero errors, failures or skips. Three optional PyTorch-dependent
modules were explicitly not run. No model fit or original publisher
data access occurred. Temporary one-shot CI removed afterwards.
