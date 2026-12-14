# WSD005 — Source-level verification on real Swedish publisher bytes

**This is a Level 1 source-readiness result, NOT a real word-sense
prediction experiment.** Pre-declared [protocol](PROTOCOL_WSD005.md), with
source-observed corrections preserved in [Amendment 01](AMENDMENT_01_WSD005.md)
and [Amendment 02](AMENDMENT_02_WSD005.md). All source records came directly
from the pinned public Språkbanken ZIP in hosted two-core verification and
are **not committed to this repository**.

- Publisher: Gerlof Bouma, SweWiC 2.0 (2023), DOI
  `10.23695/cxtk-xe95`; test/dev CC BY 4.0, complete train/dev/test
  package CC BY-SA 4.0 per publisher license summary.
- Original publisher ZIP **601,758 bytes**, SHA-256
  `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`; documentation SHA-256
  `e13c5b115d7e3a143825e56cea6890df3fb70ac66c8d37c5d2714c71045a8c5c`.
- Reproducible runner: Python 3.11.18; **47/47 focused tests** passed,
  run [#49305396780](https://github.com/Hugloss/tokenizer-engine/actions/runs/49305396780),
  source commit `78d920fc082d9f876de90e1cfa5e8ad803764e74`.
- [Full machine-readable receipt](receipt_WSD005.json) archives only
  reproducible checksums, counts, overlap source row IDs, provenance and
  important negative findings. **Zero original sentences are redistributed.**

## Exact source counts and label verification

| Original publisher member | Train | Development | Test |
| --- | ---: | ---: | ---: |
| Rows | 4,486 | 500 | 1,000 |
| Same-sense labels | 2,243 | 250 | 500 |
| Different-sense labels | 2,243 | 250 | 500 |
| Annotated occurrences not accepted by current whole-word router | 45 | 0 | 2 |
| Within-split repeated identical pairs | 0 | 0 | 0 |

All 5,986 records passed JSONL and strict UTF-8/NFKC focus-position
verification. The parser required the actual publisher's **string** labels
`same_sense`/`different_sense` and nested
`word.location.start/stop` fields; the initial incorrect boolean/flat
assumption failed and remains documented. No metadata was given to models.

## Critical source split qualification (negative finding)

**One exact development–test duplicate exists:** original data rows
`dev:4` and `test:455`, matching labels. No train–dev or train–test
identical pair was found. There are no conflicting labels across duplicates.
The publisher's unmodified 1,000-row test remains a valid complete inventory,
but it is **NOT qualified as an exactly pair-disjoint dev/test evaluation**.

| Source-derived evaluation view | Pairs | Same sense | Different sense |
| --- | ---: | ---: | ---: |
| Original test, unfiltered | 1,000 | 500 | 500 |
| Test without train/dev exact pair collisions | **999** | **500** | **499** |
| Clean test with both focuses compatible with the current word router | **997** | **500** | **497** |

The 999 clean test identifiers are exposed through
`DatasetAudit.clean_test_case_ids`; the 997 router-ready subset through
`DatasetAudit.router_eligible_clean_test_case_ids`. These are public,
immutable, source-derived data **views**, not oracle word senses.
Full-test denominators must still include abstaining/ineligible cases when
comparing full-test performance.

Focus-surface overlaps (different from identical-pair leakage) are
`train/dev=228`, `train/test=366`, `dev/test=340`. None of these
counts proves lemma-disjointness or publisher-source-disjointness.
**Do not use these overlaps to claim an unseen-word generalization test.**

## What remains blocked

No supervised Swedish WiC model was fit and **no real model outputs or
accuracy were measured** in WSD005. Subsequent Level 2 work must separately
pin model initialization, common sense inventory and train-only/validation-only
selection, plus explicit 999 clean test, 997 router-ready and full 1,000 test
denominators with abstentions. Always compare 50% publisher-balanced
majority-class references and expose error/coverage tradeoffs.
