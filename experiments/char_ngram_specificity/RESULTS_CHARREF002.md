# CHARREF002 — TRAIN-exclusive n-gram evidence for selective abstention

**Date:** 2026-12-15. **Preimplementation protocol:**
[PROTOCOL_CHARREF002.md](PROTOCOL_CHARREF002.md), committed at
`59a0e2eeef4e9b092c3dffc171279d5e2e2df3` **before the new model
implementation and scored results**.

**Important:** this is a retrospective, deliberately authored public
challenge, **not** an independent held-out company or supplier sample.
Neither the new 100% score nor the posthoc negative controls establish real
SNI, compound, synonym or spare-parts prediction accuracy.

## One frozen candidate and why

The frozen CHARREF001 character n-gram reference recognized all answerable
examples but incorrectly forced labels on both underspecified controls per
domain. This experiment leaves that exact baseline unchanged. A
`train_exclusive_gate` permits its selected class only if the query
shares **at least one** within-word 3–5-character gram observed in TRAIN
examples of this class and in **no TRAIN examples of any other class**.

This is a TRAIN-only distinct-class membership test; repeated documents
from one class do not turn one gram into multiclass evidence. There is
**no two-group minimum**, because WORD002 previously showed that dropping
rare features can reduce accuracy and class coverage. The gate does not
learn synonyms or reconstruct meanings. It uses no TEST or validation
labels to fit its gram inventory; original CHARREF001 cosine ranking,
case policies, abstention and weights remain unchanged.

## Frozen public cohort: completed full-denominator comparison

The original public 16 TRAIN and 24 VALIDATION rows and their exact
source SHA-256 digests are unchanged. Each domain has eight TRAIN,
ten answerable VALIDATION and two explicitly underspecified cases.

| Original authored domain | CHARREF001 original | CHARREF002 single-gram TRAIN-exclusive gate |
| --- | ---: | ---: |
| Fictional SNI activities, overall | 10/12 (83.33%) | **12/12 (100%)** |
| Fictional SNI answerable Top-1 | 10/10 | 10/10 |
| Fictional SNI correct abstentions | 0/2 | **2/2** |
| Fictional spare parts, overall | 10/12 (83.33%) | **12/12 (100%)** |
| Fictional spare-parts answerable Top-1 | 10/10 | 10/10 |
| Fictional spare-parts correct abstentions | 0/2 | **2/2** |

Per domain: baseline-only correct 0, gate-only correct 2, both-correct
10, both-wrong 0. No negative examples were excluded or reweighted.
These are first-party-authored examples whose intended distinctions
were known when the model family was designed. The improvement is
**specific to this cohort**, not a statistically independent
performance estimate, calibrated confidence or deployment permission.

[Exact aggregate receipt](RECEIPT_CHARREF002.json) retains all 24 cases'
count denominators and paired correctness but no raw vocabulary,
training labels, source IDs, MPNs or sentences.

## Postimplementation adversarial findings (not preregistered)

After observing 12/12, I deliberately sought examples that would
disprove interpreting class-exclusive n-grams as semantic evidence.
These counterexamples were *not* used to modify the frozen gate:

| New fictional stress input | Observed baseline / gate | Interpretation |
| --- | --- | --- |
| TRAIN painting: `bolaget erbjuder målning`; TRAIN plumbing: `bolaget monterar rör`; query `bolaget erbjuder` | `painting` / `painting` | **False positive:** a class-specific sales phrase does not establish a painting activity. The gate fails to abstain. |
| TRAIN class a: `axel liten`; TRAIN class b: `axel jättelångmycket`; query `axel` | `a` / abstain | **Overabstention relative to baseline:** the winning cosine example is shorter, but all query grams occur in both classes. This does not prove which class is correct. |

The first result is a concrete remaining risk: the gate can use
*class-exclusive boilerplate*, not only genuine domain terms.
The second shows intentional coverage cost when no exclusive
TRAIN source evidence exists. They are preserved as named negative
controls in the committed test file. **Do not tune a stopword list,
minimum gram count or threshold on these now-visible examples and
then claim new held-out accuracy.**

## Actual local verification

- Python 3.13, standard-library-only, reconstructed exact-source
  CHARREF001 benchmark and unchanged original public JSONL files.
- New focused tests: **14/14 PASS** under **each** `PYTHONHASHSEED=0`,
  `1`, and `43` (42 executions). Previous CHARREF001 focused tests
  separately **11/11 PASS** in the same container.
- Exact local Git content blobs match the connected GitHub files:
  `benchmark.py` `f67b59797d0eb7424b027804dae5e5d6afd85828`,
  `test_benchmark.py` `e5569ead300a048e714cefa159a2cfeea82dccd5`,
  `RECEIPT_CHARREF002.json` `fa37c1363cc7ed68550417fcc88e11ce69e8fd71`.
- Tests confirm original CHARREF001 predictions remain identical
  for every original held row; within-word gram scans are done once per
  TRAIN record and once per query; label membership does not
  confuse repeated same-label records with independent classes;
  `10mF` and `10MF` remain distinct in parts, and report/repr avoid
  printing private vocabularies by default.
- This is **not** a full independently checked-out tokenizer-engine
  suite, the separate private classification/supplier suites, or a
  rights-reviewed original-data evaluation. No GitHub Actions used.

## Recommendation

**Keep CHARREF002 as a nonpromoted accuracy diagnostic.** Before allowing
it as a private SNI/spare-parts challenger, run it alongside the
actual stronger SNI char/hybrid and parts technical+SI models on one
independently authorized, frozen TRAIN and company/supplier-disjoint
VALIDATION. Include boilerplate-only negatives, uncommon true terms,
synonym/compound false positives, macro Top-1, source worst-case,
abstention and Top-k tie bounds. Only one preselected candidate
may face an independent future TEST. A 12/12 authored score is not
grounds for changing production behavior.
