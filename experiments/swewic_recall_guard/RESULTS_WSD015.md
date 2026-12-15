# WSD015 — Real Swedish same-sense recall improves, but false matches worsen

**Outcome: MIXED / NOT PROMOTED.** The preregistered DEV-only decision
threshold improved same-sense sensitivity on SweWiC 2.0, but did not
improve overall test accuracy and exceeded the desired 20% false-positive
ceiling on the clean test. There was **no model-weight training or additional
Swedish word-sense knowledge**. This experiment is a *binary WiC* quality
tradeoff, not actual compound, metaphor or synonym understanding.

## Source, protocol and execution identities

- Preregistered before implementation in [PROTOCOL_WSD015](PROTOCOL_WSD015.md),
  commit `c950cd47dfbe29e063799ecd7c61f0cb25d1c09f`, starting from main
  `ed8c88179b95186cfa74e7bd6b097f3282c98e80`.
- **Original source-bound test**:
  [GitHub Actions #49475044502](https://github.com/Hugloss/tokenizer-engine/actions/runs/49475044502),
  exact checkout `05fdc2e5477cbb564f974402c1c38ade5343d350`,
  Python 3.11, **2 CPU affinity**. All **31/31** focused algorithm,
  source identity and frozen WSD014 compatibility tests passed.
- Original publisher: Gerlof Bouma / Språkbanken, SweWiC 2.0 (2023),
  DOI `10.23695/cxtk-xe95`, original train/dev/test license CC BY-SA 4.0.
  ZIP SHA-256 `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`,
  validated with existing WSD005 source-specific checks.
- Exact original publisher sizes: **4,486 train**, **500 dev**, **1,000
  full test**, **999 exact-pair-clean**, and **997 router-compatible clean**.
  The original dev:4/test:455 duplicate is retained in the unrestricted
  1,000-case inventory and excluded only in the predefined clean view.
- WSD014 train-only character 3/4/5-gram IDF feature identity is
  `53b4923912c811461ce2881a02688601d4a90fd3a1125489000372048f3fd98c`.
  No altered source lexicon, model, input context window or tokenizer.
  Original WSD014 baseline DEV 285/500, full 570/1,000 and clean
  569/999 all exactly replayed before comparisons.

## Preregistered cutoffs and development-only selection

21 fixed thresholds `0.000, 0.005, ..., 0.100`; prior cutoff
**0.05**. Accept a DEV candidate only if negative-class correctness
>=**200/250**, DEV aggregate correctness loses no more than 10
examples and same-sense true positives improve by >=**10/250**.
Among eligible cutoffs choose more same true positives, then more
total correct, then higher cutoff. The winning DEV cutoff was **0.03**.

| Original DEV outcome / 500 | WSD014 B0, 0.05 | WSD015 guarded, 0.03 |
| --- | ---: | ---: |
| Same-sense true positives | 50/250 | **79/250** |
| Different-sense true negatives | **235/250** | 207/250 |
| Same-sense recall | 20.0% | **31.6%** |
| Different-sense specificity | **94.0%** | 82.8% |
| Correct total | 285 (57.0%) | **286 (57.2%)** |

The 0.03 candidate passed the **DEV** admission gate without test
label-based adjustments. A development safeguard is an *empirical
source-specific constraint*, not a population or held-out guarantee.

## All original test outcomes

| Cohort / correct | WSD014 reference 0.05 | DEV-selected WSD015 0.03 |
| --- | ---: | ---: |
| Full test 1,000 | **570 (57.0%)** | 566 (56.6%) |
| Exact-pair-clean 999 | **569 (56.96%)** | 565 (56.56%) |
| Router-compatible clean 997 | retained in original numeric receipt | retained in original numeric receipt |

### Primary same-999-case confusion matrix (500 positive / 499 negative)

| Quality metric | Reference 0.05 | Guarded 0.03 |
| --- | ---: | ---: |
| TP — same meaning correctly chosen | 109 | **167** |
| TN — different meaning correctly rejected | **460** | 398 |
| FP — different meanings falsely matched | **39** | 101 |
| FN — same meanings incorrectly rejected | 391 | **333** |
| Same-sense recall | 21.80% | **33.40%** |
| Different-sense specificity | **92.18%** | 79.76% |
| Precision among predicted "same" | **73.65%** | 62.31% |
| F1 on "same" | 33.64% | **43.49%** |
| F2 on "same" (recall-weighted) | 25.37% | **36.82%** |
| Overall exact accuracy | **56.96%** | 56.56% |

The policy succeeds at recovering **58 extra same-sense examples** but
incorrectly labels **62 more different-sense examples** as equivalent.
Test negative specificity **398/499 = 79.76%** is slightly under the
development guard's required 80%, demonstrating that development
admission did not transfer to test. No threshold is retuned afterward.

### Same-case exact paired comparison

| Joint case outcome | Count |
| --- | ---: |
| Both policies correct | 507 |
| Baseline only correct | **62** |
| WSD015 only correct | **58** |
| Both wrong | 372 |
| Total | **999** |

Net correctness: **-4/999** for WSD015, exact two-sided paired
McNemar **p = 0.78432818**. No overall accuracy superiority is
established. Positive-recall improvement is a *tradeoff*, not a safe
semantic-equivalence predictor.

## Original immutable evidence and negative receipts

- [Numeric original receipt](receipt_WSD015.json): both policies across
  complete/dev/clean/eligible views, every confusion/F-score/balanced
  accuracy, source/feature/protocol/code SHA-256, full 21-cutoff DEV
  threshold sweep and exact paired test.
- [Complete 1,500 original case outcomes](receipt_WSD015_cases.json):
  original IDs, Boolean same/different labels and decisions. **Only
  development cases** additionally include their numeric character scores
  for independent cutoff replay. No publisher sentence, focus string,
  private question, lexical source metadata or model weight is stored.
- [Independent no-download auditor](audit.py): rechecks immutable
  original DEV score/label digest, all candidate cutoffs and guards,
  full/clean confusion/paired statistics, model/source identities and
  altered/corrupted original receipts. The 997 source-eligibility mask
  requires original annotated publisher spans and **cannot independently
  be recovered** from the intentionally redacted public trace.
- Any unsuccessful verification attempt must remain documented separately;
  a successful unit test is not a new unseen semantic accuracy result.

## Scientific decision

**Do not change the default WSD014 policy or authorize automatic
synonym/metaphor/compound expansion from WSD015.** The higher same-sense
recall is balanced by substantial false matches and worse total
accuracy; the empirical DEV specificity threshold also fails slightly
on test. The 999-case original test has been evaluated many times since
WSD006, so this is strictly **post-existing-test exploratory** evidence,
with unadjusted paired p-values and unproven lemma/source/domain
disjointness. Separate rights-cleared, independently reviewed lexical
sense, compound and figurative cohorts are still required.

## Independent archived-receipt audit, failure and correction

**Original first audit #49475455632 FAILED**, after the real-source
experiment and its initial 31/31 correctness tests had already passed.
The model or its original test numbers were not responsible.
The case trace had been rewritten using JavaScript JSON serialization:
some original Python decimal `0.0` score tokens became integer `0`.
Although these are numerically equal, Python's canonical score/label
SHA-256 intentionally distinguishes float from integer tokens and
correctly rejected the inconsistent archived trace. The failure and
its error transcript remain available in the original workflow run.

The correction at commit `8bed8fe69c49fe6f31456742401e537ed2a92049`
restored the **unaltered original compact Python JSON** emitted by
the verified source-bound original run. No model decisions, cutoff,
gold labels, original numeric results or source code were edited.

[Independent repaired audit #49475592095](https://github.com/Hugloss/tokenizer-engine/actions/runs/49475592095)
**SUCCEEDED**: **52/52** focused source/numeric/paired/corruption
tests and **54/54** research-ledger tests passed; the catalog
reported **70/70 reviewed directories**, **zero unreviewed**.
The original 500 DEV and 1,000 TEST case IDs and exact decisions
reproduced the reported 569→565 clean result, the 21-cutoff DEV
sweep and all exact paired comparisons without downloading publisher
text. The 997 source-eligibility mask remains only original-source
verified, not independently reconstructed from redacted traces.

[Machine verification record](VERIFICATION_WSD015.json) separates
the original successful real-data run, the failed audit, the precise
JSON encoding correction and the final successful no-source audit.
Both temporary branch-only GitHub Actions workflows were deleted
after qualification; no recurring hosted job is introduced.
