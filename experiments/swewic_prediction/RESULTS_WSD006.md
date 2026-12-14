# WSD006 — first full real Swedish contextual meaning prediction results

**Source:** SweWiC 2.0, Bouma / Språkbanken Text (2023), DOI
`10.23695/cxtk-xe95`; original train/dev/test package CC BY-SA 4.0.
Exact original source ZIP SHA256
`5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`, schema and one dev/test duplicate
previously checked in [WSD005](../swewic_evaluation/RESULTS_SOURCE_WSD005.md).
**No original publisher sentences or metadata are redistributed.**

Preregistered [protocol](PROTOCOL_WSD006.md) fixed all four families,
7 features, 250 epochs, L2, word-window width, threshold grids and
selective-abstention policy **before fitting or viewing test labels**.
Training 4,486 original pairs; development 500; test 1,000; primary
exact-pair-clean test 999; optional router-compatible-clean 997.
No test-set threshold retuning, no learned SALDO sense-ID labels.

Short hosted Python **3.11.18**, two CPU affinity, run
[49306774882](https://github.com/Hugloss/tokenizer-engine/actions/runs/49306774882),
source `fd24453d210904330d5e4d7d66e3e71d3d640b0a`: **34/34 focused tests passed**. Raw
[1,000 test and 500 dev per-case prediction receipts](receipt_WSD006.json)
contain case IDs, Boolean same/different labels, probability and all
model decisions, never publisher sentences. Independent audit required
before merging.

| Predeclared model | Dev correct / 500 | Clean test correct / 999 | Clean test accuracy |
| --- | ---: | ---: | ---: |
| Constant different-sense baseline | 250 | 499 | 49.95% |
| Same original focus form | 277 | 519 | 51.95% |
| **Train-IDF contextual window cosine** | 273 | **542** | **54.25%** |
| Fixed-feature logistic (250 train-only epochs) | **284** | 531 | 53.15% |
| Logistic selective 15% dev-error policy | 0 selected | 0 selected | **Undefined — complete abstention** |

The best clean-test model's 95% Wilson accuracy interval:
**51.15%–
57.32%**;
logistic **50.05%–
56.23%**.
None of these endpoints imply distribution-independent guarantees.

All 1,000 original test cases: cosine 543/1000
(54.30%),
logistic 532/1000
(53.20%).
Exactly pair-disjoint router-compatible clean 997: cosine
540/997
(54.16%),
logistic 530/997
(53.16%).
All full/clean/compatibility metrics, false positives/negatives and case
abstentions are retained, not best-case filtered.

## Paired independent test observations (exploratory inference)

On the identical 999 clean test pairs, cosine vs always-different:
**93** pairs correct only
for cosine and **50** correct
only for the majority baseline; two-sided exact McNemar p
**0.00041**.
Cosine vs learned logistic: **217**
vs **206** discordant successes,
two-sided p **0.627**.
These optional paired tests do not alter model selection and should be
treated as exploratory after comparing several predeclared baselines.
The observed 1.10-percentage-point cosine advantage over logistic
is **not** convincing evidence of superiority between those two models.

## Regressions, failure cases and limitations retained

- Logistic's development fit was **56.80%**
  but fell to **53.15%** on clean test.
  It did **not** beat the fixed contextual cosine baseline on real heldout.
- Cosine's development cutoff was `0.05`, logistic's
  `0.45`, both chosen on the 500 dev cases only.
- **No confidence cutoff** among the predeclared candidates achieved at
  least 30 dev decisions and <=15% dev selected error; the selective
  policy rightly **abstained on 100%** of original/clean cases.
- Source differs train vs test (Wiktionary vs SALDO); exact-pair leakage
  removal does not create lemma-disjointness. A 54% binary WiC score
  does **not** prove reliable per-occurrence sense IDs, grammatical
  synonym expansions, or a new general Swedish language model.
- All four standard-library candidates are intentionally lightweight;
  no external LLM, embedding model or GPU was needed. Avoid further
  tuning against this same heldout test set.

**Frozen model SHA256:** `0635d940bb60db8e8762407c7ba8bed00d557aafd591ee16fbc93a0a2d264d12`;
train-only IDF vocabulary: **6316** terms;
model features and training run parameters available in machine receipt.
