# WSD018 — Development-gated binary decision portfolios for Swedish WiC
**Administrative original-source amendment:** This method was first
preregistered under the provisional WSD015 identifier at commit
`6cdbf5ed9f0ab3a3152929986f391f329574b8ae`, **before** its
original model implementation or real-data scoring. Independent PR #97
subsequently merged a different, source-qualified WSD015 recall-guard
experiment. This study is renamed WSD018, without changing its
predeclared Boolean policies, source gold, development-only selection
thresholds, results or original numeric receipts. See
[AMENDMENT_WSD018_01.md](AMENDMENT_WSD018_01.md). This current
canonical path is a **post-evaluation numbering correction**, not a
new preregistration or an opportunity to fit the test cases.

**Preregistered before computing development or test portfolio outcomes.**
Source `main`: `ed8c88179b95186cfa74e7bd6b097f3282c98e80`.
This is a post-WSD014 **accuracy and selective-reliability analysis**,
not a new pretrained or production word-sense model.

## Why this experiment

WSD014 independently archived train-only character, word and fixed-blend
decisions for SweWiC 2.0. Its `char_idf` improved correct clean
test predictions from 542/999 to 569/999, but detected only 109/500
true same-sense pairs. Simply maximizing overall accuracy risks
hiding how strongly the model prefers the "different" class.

Can a **fixed, label-blind decision portfolio** offer a better
same-sense / false-positive tradeoff or reveal whether selective
abstention actually improves accuracy, without retraining,
downloading publisher material or tuning on the previously viewed test?

## Original fixed source and label-use boundary

Original WSD014 `receipt_WSD014_cases.json` Git blob
`2e6e4a87ce2de85871582997a40f2d37b862847d`; `receipt_WSD014.json`
Git blob `2022048071fcaddb9196d34906ffa50f41187ffe`.
Original complete **development trace** SHA256
`358dd3dd537fd397b3009f6e96441c6f4f9b06285878994589f5d148e6ed50cb`;
original complete **test trace** SHA256
`5f59ad002a2a5b9b5bb5c6d318cbf90e8aaaef3dc2c96143a326f8ee26c2d17a`.
The original publisher/source ZIP SHA256
`5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`
is metadata, not a license to republish text.

Exactly 500 DEV and 1000 TEST Boolean gold/decisions with source IDs.
Primary exact-clean TEST removes **only** original documented
`test:455`, leaving 999. Include full original 1000 and DEV
separately. Do NOT infer the 997 router-eligible subset without
source offsets (not archived in the redacted receipt).

`word_idf`, `char_idf`, `blend_50_50` original predictions and
their train-only fitted model / threshold history are **unchanged**.
The new portfolio receives **only** an opaque case ID and three
named Boolean predictions. It may never receive a label, text,
lemma, publisher context, source split or rationale. Gold labels
enter only the independent scorer. No private learning knowledge
bank, network model request, publisher sentence or new trained
feature weights are permitted.

## Fixed candidate decisions (no test-label tuning)

Given original `W` word, `C` char, `B` blended Boolean predictions:
- `char_reference`: C (the existing WSD014 selected method).
- `word_reference`: W.
- `blend_reference`: B.
- `positive_union`: W or C or B. Favors same-sense recall.
- `positive_intersection`: W and C and B. Favors specificity.
- `majority`: at least two of W,C,B predict same.
- `unanimous`: select only if W=C=B; otherwise **abstain**.
- `word_char_agreement`: select only if W=C; otherwise **abstain**.
  The blended model may be strongly correlated with both; these
  are engineering agreement controls, NOT independent-source votes.

A new reusable `tokenizer_engine.binary_vote_portfolio` module
exposes frozen source-neutral `BinaryVote`, `PreparedBinaryVotes`,
`PortfolioDecision`, `prepare_binary_votes()` and `.decide(policy)`.
Consume each original vote iterable ONCE, expose all original votes
and immutable source fingerprint, fail closed for absent/duplicate
models, malformed/Unicode case IDs, Boolean-like ints, missing
or unreviewed candidate names and abstention counts. Any input
model abstention causes **all** fixed portfolios to abstain; the
studied WSD014 archived predictions have no nulls. Never silently
treat `None` as `False`, and never substitute a model vote for gold.
Default existing WSD014/WSD001 public APIs remain unchanged.

## Frozen development-only selection and admission rule

On original 500 DEV labels, calculate total correct, TP/250, TN/250,
FP/250, FN/250, abstentions and class-conditional recall for all
eight policies. Only the **three full-coverage portfolios** union,
intersection and majority can compete as an eligible replacement
for B1. An alternative is *DEV eligible* iff all three hold:

1. >= **five more total correct** than `char_reference` / 500;
2. >= **ten more true same-sense positives** / 250;
3. <= **ten additional different-sense false positives** / 250.

Choose among eligible alternatives by highest DEV correct,
then highest DEV same-sense TP, then lowest DEV FP, then fixed
priority majority > union > intersection. If none eligible,
select `char_reference` as the **preregistered default**.
All decision criteria are frozen before observing any portfolio
test results. Even a DEV-eligible alternative is NOT automatically
promoted to the production API or claimed as new unseen-test
superiority, because the TEST labels have been historically
observed by the broader research program.

`unanimous` and `word_char_agreement` are never picked for
full-coverage classification. Their selected correctness, both
class-specific selection coverages, selective false selections
and abstentions must be reported with the original 500/999
denominators; no selective-only score replaces coverage.

## Outcomes and failure gates

Preserve complete new raw `id, gold, predictions, all 8 portfolio
decisions, abstention reasons` for 500 DEV + 1000 full TEST, with
original source SHA256s, original model/vote fingerprint, exact
source-identified output digest, original study commit and
two independent PYTHONHASHSEED=0/123 receipts.
No source text/lemmas in public artifacts.

Report for DEV, 1000 full TEST and primary clean 999:
all 8 policies, 0/1 correctness, selected/abstained, same/different
TP/TN/FP/FN, same/different selective coverage and correctness,
balanced accuracy on **full denominator** (abstention counts wrong),
the candidate selected by DEV only and complete paired original
`char_reference` versus the DEV-selected full-coverage alternative
on exact same cases. Independently audit results without rerunning
a model or using headline summaries.

Negative findings, e.g. increased FPs, fewer same-sense examples,
no eligible challenger, high selected-only apparent score but weak
coverage, or lower TEST score must stay in the original receipts.
Do not retune thresholds, 3/4/5-gram weights, allowed combinations,
source cases or the clean exclusion after first TEST measurement.
Test the new package API with first-party fully authored dummy votes
before reading source-case outcomes, including evidence immutability,
unseen model IDs, malformed types, all-null abstention, order invariance
and exact selectable/nonselectable policies.

## Scope limits

This is **binary same/different Swedish word-in-context usage**,
not a per-sense ID, compound interpretation, synonym substitution,
idiom/metaphor interpretation, reliable calibrated posterior
or language-model quality evaluation. The original TEST labels
were previously examined in WSD006/WSD007/WSD014; any WSD018 TEST
result is a *descriptive, exploratory reanalysis*, not a fresh blind
prospective test. No computational speedup, publisher rights
attestation, vLLM throughput or peak RSS memory claim follows.
Use Python3.11 standard library, short independent hash-seed jobs,
explicit original SHA audits; remove temporary CI workflow.
