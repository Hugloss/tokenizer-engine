# WSD014 — First real Swedish train-only character-context accuracy experiment

**Outcome: positive exploratory paired result, not a production model promotion.**
Completed 2026-12-15 on exact, pinned publisher SweWiC 2.0 data. This
experiment predicts binary *same meaning or different meaning* across two
Swedish contexts. It does **not** solve compound interpretation, lexical
synonym substitution, metaphor interpretation or a learned sense inventory.

## Preregistration and original source provenance

- Preregistered [protocol](PROTOCOL_WSD014.md) committed first at
  `baf05043bcef720d161acde852e4be8ecb68164e`.
- Model and evaluation implementation committed before evaluation at
  `12109d0f3d78c22d0420d3e8fb59e252ff646030` and
  `350a94bd137da1c47d7c2ca5aa9b52e4a4936df1`.
- Exact measured checkout:
  `ee16f8445d93d5bd793ca0672b7bdd63c4457177`.
- Original [GitHub Actions #49471900037](https://github.com/Hugloss/tokenizer-engine/actions/runs/49471900037):
  **SUCCESS**, Python 3.11, 2 CPU affinity, 18/18 focused tests PASS,
  then one original, complete real dataset execution.
- Publisher: Gerlof Bouma / Språkbanken, SweWiC 2.0 (2023),
  DOI [10.23695/cxtk-xe95](https://doi.org/10.23695/cxtk-xe95),
  original full train/dev/test license CC BY-SA 4.0. ZIP SHA-256:
  `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`.
  Source verified via existing WSD005 checks with no original sentences,
  words, lexical metadata or trained weights committed.
- Counts: 4,486 train pairs, 500 dev pairs, 1,000 full test pairs.
  Primary 999 exact-pair-clean excludes known original dev:4/test:455;
  additionally 997 router-eligible clean pairs tracked.
- Training-only IDF vocabulary: **37,473** character grams from 8,972
  original training focus occurrences. Character substrings of casefolded
  context words, lengths 3/4/5, with ^/$ token boundaries. The focal
  word span is excluded. No learned neural vectors, pretrained
  embeddings or third-party NLP packages.

## Exactly preregistered candidates

| Method | Dev correct / 500 | Dev accuracy | Dev-selected cutoff |
| --- | ---: | ---: | ---: |
| B0 — WSD006 word-IDF cosine | 273 | 54.60% | 0.05 |
| B1 — train-only character-IDF cosine | **285** | **57.00%** | 0.05 |
| B2 — fixed 50/50 word/character blend | 282 | 56.40% | 0.05 |

Only DEV determined the cutoffs and B1-versus-B2 challenger selection;
B1 exceeded B0 by +12/500, passing the predeclared +5/500 gate.
The word-IDF control **reproduced** frozen WSD006 dev 273/500,
full test 543/1000 and clean test 542/999 before comparison.

## Original publisher test outcomes

| Method | Full 1,000 | Primary clean 999 | Router-compatible clean 997 |
| --- | ---: | ---: | ---: |
| B0 word-IDF | 543 (54.30%) | 542 (**54.25%**) | 540 (54.16%) |
| B1 character-IDF | 570 (57.00%) | **569 (56.96%)** | **567 (56.87%)** |
| B2 50/50 blend | 556 (55.60%) | 555 (55.56%) | 553 (55.47%) |

Complete primary exact-clean confusion matrices:

| Method | TP / 500 same | TN / 499 different | FP | FN |
| --- | ---: | ---: | ---: | ---: |
| B0 word-IDF | 93 | 449 | 50 | 407 |
| B1 character-IDF | **109** | **460** | **39** | 391 |
| B2 50/50 blend | 95 | 460 | 39 | 405 |

B1's true-positive recall is only **109/500 = 21.8%**, while
true-negative accuracy is **460/499 = 92.18%**. This is a material
**negative quality limitation**: most same-sense pairs remain missed,
even though overall and balanced accuracy improve. This is not a
production-quality semantic interpreter.

## Exact paired comparison on identical 999 clean test cases

| Exact joint outcome | B1 character vs B0 word | B2 blend vs B0 word |
| --- | ---: | ---: |
| Both correct | 509 | 523 |
| Baseline only correct | 33 | 19 |
| Candidate only correct | **60** | 32 |
| Both wrong | 397 | 425 |
| Net correctly classified | **+27** | +13 |
| Exact two-sided McNemar p | **0.0066950** | 0.0919145 |

The +27 improvement is **+2.70 percentage points** at full 100%
prediction coverage. The exact paired probability accounts for
same-case dependence; the blend's improvement is **not statistically
persuasive at 0.05**. These p-values are exploratory, **unadjusted for
candidate multiplicity** and cannot undo the historical test exposure.

## Independent receipts and reproducibility

- [Numeric source/metrics receipt](receipt_WSD014.json):
  original ZIP/member checksums, code SHA-256, learned train-only
  feature digest, all cohort confusion matrices and exact rational
  p-values, selected development policy, limitations.
- [Complete 1,500 original Boolean observations](receipt_WSD014_cases.json):
  all 500 dev and 1,000 test case IDs, original binary gold labels and
  all three decisions, including **every failed/regressed example**.
  Only case IDs/Booleans are committed — no original publisher sentences.
- [Independent no-network auditor](audit.py): checks source identities,
  developer/train cutoff, every archived decision digest and full/clean
  confusion/paired statistics, rejecting corrupted case/summary evidence.
  The separately reported 997 router-eligible subset requires publisher
  focus offsets to reconstruct and cannot independently be audited from
  this intentionally redacted receipt alone.

## Interpretation and follow-up

**Retain B1 as a separately selected experimental challenger, not the
default `tokenizer_engine` API.** The tested source's original
WSD006/WSD007 clean labels were already visible on 2026-12-14, and
train source (Wiktionary) differs from dev/test (SALDO). Exact pair
cleanup does not establish lemma-, source- or domain-disjointness,
and repeated research on this test creates a model-selection risk.

Even the positive +27 correct pair result is a **binary same/different
word-sense signal**; it is **not** a demonstrated improvement in
Swedish compound decomposition, synonym substitution or metaphor meaning.
Real advancement on those tasks needs newly reviewed rights-cleared
sense/paraphrase/idiom gold, source and expression-disjoint splits,
new untouched test cases, calibrated abstention and independent
model comparisons. A model that confidently guesses many same-sense
cases incorrectly should not be made an automatic expansion authority.
