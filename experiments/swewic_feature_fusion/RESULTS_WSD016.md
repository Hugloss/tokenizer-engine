# WSD016 — Train-only word+character feature fusion, DEV-only negative result

**Status: original real Swedish development comparison completed; preregistered
balanced-accuracy admission FAILED. No model promotion and no TEST read.**

The [fixed WSD016 source protocol](PROTOCOL_WSD016.md) was committed at
`c2b5c4558d0b725f2da0a45096e83fc554257ee1` BEFORE model/source execution,
on main `ed8c88179b95186cfa74e7bd6b097f3282c98e80`.
This is a distinct new **train-fitted eight-feature** model; concurrent
WSD015 PR #97 independently tests guarded cutoff selection on existing
character-only scores. No historical WSD006, WSD014, WSD015 or package
source or receipt was modified.

## Original publisher source and exact execution

The verified original SweWiC 2.0 publisher archive (Bouma, Språkbanken,
2023, DOI 10.23695/cxtk-xe95; CC BY-SA 4.0) is identified by immutable
ZIP SHA256
`5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`.
Exactly **4,486 original TRAIN** word-pairs and **500 DEV** word-pairs
were parsed by pinned JSONL SHA256. The TEST ZIP member was listed and
size-checked for archive integrity but **never opened, parsed or scored**.
Original ZIP bytes (containing test members) were hash-verified in
memory; the test data were not physically absent from the archive.
Neither original publisher sentences, focus strings, trained weights,
private knowledge bank nor publisher raw ZIP entered Git.

[Original successful exact-checkout job #49476085375](https://github.com/Hugloss/tokenizer-engine/actions/runs/49476085375),
commit `6ffb54cb4422ff5e040ba69347b3656105f8c0b5`, Python **3.11.18**, exactly two CPU affinity cores
**[0,1]**, hash seed **0**. Original numeric receipt source SHA256
`cd88d507dbd085748c18902f3f071dce053e91a508abd1969068f7093a5c6bb5`, archived in [receipt_WSD016.json](receipt_WSD016.json).
This retains **all 500** DEV case IDs, Boolean same/different labels,
original fixed control decisions, *one* new fused score and
choice per case, all **11** calibration grid results, all negative
comparisons and immutable code/source/fit identities. No raw publisher
sentences or pretrained weights.

The original WSD014 character cosine is verified to reproduce exactly
**285/500 DEV correct** at fixed cutoff 0.05. The WSD006 seven-feature
logistic at fixed 0.50 and WSD014 char cosine at fixed 0.05 are
**unchanged** control algorithms. New single candidate WSD016 uses
the original seven train-only word context features **plus** the
original train-only WSD014 3–5-gram context IDF cosine as an eighth feature,
fitted using **250 full-batch epochs**, learning rate 0.8, L2 0.01,
zero-initialized weights, no DEV/TEST label fit and no new candidate tuning.
Original context/gram representations are reused.

## Prespecified DEV calibration and audit subsets

Only the original case ID determines the **60/40** split, via frozen
`SHA256("WSD016-dev-calibration-v1|" + case_id)`. There were **276**
selection cases and **224** audit cases, each exceeding original
100-same/100-different support guards. DEV labels were already
available historically; this subdivision is **not a prospective blind
holdout**, although the audit rows did not determine this new model's
chosen threshold.

The full frozen selection grid `0.25, 0.30, ..., 0.75` selected
new fused probability cutoff **0.45** using SELECTION balanced
accuracy alone. All grid confusion counts and decisions are preserved
in the receipt; no audit or original TEST label tuned the cutoff.

## Development evaluation on exactly the same 224 original audit cases

| Fixed method | Correct / 224 | Balanced accuracy | Same recall | Different recall | Same F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Historical char-only cosine (.05) | **129** | **57.26%** | 20.72% (23/111) | **93.81%** (106/113) | 32.62% |
| Historical seven-feature logistic (.50) | 123 | 54.85% | 47.75% (53/111) | 61.95% (70/113) | 51.21% |
| New eight-feature logistic (.45) | 123 | **54.86%** | **48.65%** (54/111) | 61.06% (69/113) | **51.67%** |

**Primary predeclared gate failed.** The new candidate passed same
recall ≥40% and different recall ≥60% but fell short of the required
`balanced_accuracy >= max(original_controls) + 2.00pp`. It instead
regressed about **2.41 percentage points** versus the stronger char
control. On matched audit cases versus char, it corrected **39** baseline
mistakes while introducing **45** new mistakes, a net **−6/224**.
Versus old seven-feature logistic, it changed one correct to wrong and
one wrong to correct, net **0**.

The new model considerably increases same-sense detection but at the
cost of more different-sense false positives. Reporting only its
same-recall or same-F1 improvement would be misleading.

## All original 500 DEV observations (secondary, not chosen for policy)

| Method | DEV correct / 500 | Same recall | Different recall |
| --- | ---: | ---: | ---: |
| Char-only baseline | **285** | 50/250 = **20.0%** | 235/250 = 94.0% |
| Seven-feature logistic | 281 | 131/250 = 52.4% | 150/250 = 60.0% |
| Eight-feature fused candidate | **285** | 136/250 = 54.4% | 149/250 = 59.6% |

Fusion's **same headline DEV accuracy** as the char-only control
masks radically different error types. But using the same previous
DEV label source to tune and re-evaluate even a different algorithm
can be optimistic; no fresh publisher TEST evaluation was performed.

## Independent source and failure audits

Original unit/source isolation preflight:
[one failed test-check job #49475737416](https://github.com/Hugloss/tokenizer-engine/actions/runs/49475737416)
was a synthetic odd/even fixture count transcription mismatch.
The fixed SHA split was not changed; corrected test expectations
passed **11/11 under each hash seed 0 and 123** on
[#49475830638](https://github.com/Hugloss/tokenizer-engine/actions/runs/49475830638).
That intermediate job was then stopped by the read-only research
review inventory, which correctly flagged this previously unregistered
study as *unreviewed* before real execution. The study was
provisionally entered as preflight-only, **not** falsely claimed as
a measured positive model.

The subsequent [original pinned real source run #49476085375](https://github.com/Hugloss/tokenizer-engine/actions/runs/49476085375)
**SUCCEEDED**, including **11/11** WSD016 tests at both hash seeds,
unchanged WSD014 **10/10** and WSD006 **8/8** model controls,
and read-only research-ledger tests **54/54**. A separate original
receipt auditor verifies all raw DEV decisions, subset identities,
11 calibration cutoff confusion counts and negative gates without
reading publisher source files. No extra heldout TEST selection or
retry was performed after observing audit results.

## Scientific decision

**Do not promote this fusion policy.** It is a useful diagnostic that
contextual word/character features recover positive cases missed by
a conservative cosine, but simply trading specificity for recall
does not establish balanced, general semantic quality.

This source was used previously in WSD006/WSD014, is not
expression/source/lemma-disjoint, and has Wiktionary TRAIN vs SALDO
DEV domain shift. These are binary *same meaning?* labels,
**not** independent synonym equivalence, metaphor meaning, compound
segmentation or causal-language-model improvements. A new
publisher-adjudicated, untouched Swedish test (not repeatedly reusing
the existing 999 WSD014 TEST) would be required to claim an actual
model-generalization gain.

## Verified original DEV-only receipt/corruption audit

The first archive check [#49476411837](https://github.com/Hugloss/tokenizer-engine/actions/runs/49476411837)
passed **15/15 independent receipt/source/corruption controls** and
all original model tests, but failed at the research ledger because its
provisional study review used an unsupported internal assessment label.
The original publisher TRAIN/DEV data, trained coefficients, source
file hashes, original threshold and every one of the 500 archived numeric
DEV predictions were **not** changed.

The review was corrected to the supported
`real_pairwise_provisional` assessment without changing the scientific
outcome or claiming a new independently blinded benchmark.
The next [audit-only exact checkout #49476535287](https://github.com/Hugloss/tokenizer-engine/actions/runs/49476535287)
**SUCCEEDED**: independent original WSD016 evidence tests **15/15**,
WSD016 source/gold isolation tests **11/11 per hash seed** 0/123,
unchanged WSD014 **10/10**, unchanged WSD006 **8/8**,
research ledger **54/54**, **70/70 reviewed directories**, and the
standard-library package suite **522/522** with zero failures/errors/skips.
Three optional PyTorch-dependent modules were **not run**.

The original real-source fit was executed **once** at
`6ffb54cb4422ff5e040ba69347b3656105f8c0b5`.
All subsequent workflows are strictly **no-source-download receipt audits**.
The WSD016 result has NOT been rerun against publisher TEST; the
predeclared failed balanced-accuracy gate is final.

## Final exact-checkout latest-main audit and cleanup

The WSD016 branch reconciled the concurrently merged independent
WSD015 cutoff tradeoff and EXP056 synthetic six-view fusion study,
without editing either implementation or original research receipts.
WSD015's merged 999-case original TEST outcome is **565/999 versus
569/999 prior WSD014**, with positive recall **167/500 vs 109/500**
but more false-same matches **101 vs 39**; WSD016 performed NO further
publisher TEST scoring.

[Final no-source combined-main audit #49476922772](https://github.com/Hugloss/tokenizer-engine/actions/runs/49476922772)
**SUCCEEDED** on exact checked source
`71167d6e40be8ab7cbd90888bdd40635ae5c930b`:
independent WSD016 original source/whole-receipt/500-case corruption
controls **15/15**, original WSD016 source tests **11/11 per hash
seed 0 and 123**, prior WSD014 **10/10**, prior WSD006 **8/8**,
research ledger **54/54** over **72/72 reviewed experiment directories**,
and the package standard-library-only suite **531/531** with
**zero failures, errors or skips** across 60 tested modules.
Three optional PyTorch-dependent modules were **not run**, not represented
as a passing neural suite.

This independent final verification performed **no new real-data
download, training, threshold search or TEST evaluation** and did
not alter the original 500 numerical DEV case observations, code
Git blob identities or preregistered negative admission.
The temporary branch-only GitHub Actions workflow was
**deleted after successful verification** so no recurring hosted job
was added. The original source/fit remains experimental and
**not promoted to any package default or automatic meaning-equivalence
selector**.
