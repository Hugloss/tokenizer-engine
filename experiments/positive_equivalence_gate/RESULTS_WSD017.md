# WSD017 — Positive-only synonym-equivalence gate: audit does not improve precision

**Original outcome: NEGATIVE / DO NOT PROMOTE.** Calibration preferred
a higher score cutoff for a positive "same usage" claim, but the
separate 200-case development audit gained **no precision**, halved
positive decision coverage and still retained substantial false
equivalence risk. The source remains original WSD015 numeric DEV only,
**not** the SweWiC publisher TEST or original sentences.

## Frozen provenance and first execution chronology

- [Frozen protocol](PROTOCOL_WSD017.md) committed BEFORE implementation at
  `f7cbc82f724dbfbe765cfde9f09278f550996b2a`.
- Starting main: `06aa598ef50a5102c43a515426083767730eb9cb`.
- Source: separately extracted 500 **DEV-only** original WSD015
  numeric rows in [WSD017_dev_source.json](WSD017_dev_source.json),
  all with original case IDs, Boolean same/different labels and
  character-context similarity scores. Original WSD015 DEV trace SHA256:
  `8c3cdee0d917c227094c9ca7910b03320c0870cbd55c4983dca8c015e6da8eb9`.
  Source transfer did **not** copy or parse WSD015 TEST rows, publisher
  text, focus words, metadata, model weights or private examples.
- First pre-measurement short verification
  [GitHub run #49476851223](https://github.com/Hugloss/tokenizer-engine/actions/runs/49476851223)
  **FAILED**: evaluator typo in the literal copied checksum
  (`...ca8eb9` vs the exact original
  `...c015e6da8eb9`) triggered the provenance gate before
  any source partition could be evaluated. Original protocol,
  scores, gold labels and frozen policy were unchanged.
- Corrected the mistaken code constant from original WSD015
  independently verified receipt at commit
  `2ba47e30256db500a8df3311e615293c4c2da61a`,
  then performed **one original WSD017 measurement**.
- [GitHub run #49477082743](https://github.com/Hugloss/tokenizer-engine/actions/runs/49477082743)
  **SUCCESS**: all **37/37** source/protocol/positive-only tests passed,
  and the complete fixed numerical evaluation ran. Code-tested
  checkout `2ba47e30256db500a8df3311e615293c4c2da61a`;
  Python 3.11, no external publisher data or GPU inference.

## Original 300-case calibration / 200-case DEV audit

The exact full SHA256 of `WSD017-calibration-v1|` plus the original
source case ID gives deterministic order. The first 300 IDs are
calibration, the remaining 200 audit. Neither similarity, label,
original text nor lexical sense was used in partitioning.

The prespecified 10-cutoff grid was `0.05,0.06,0.07,0.08,0.09,0.10,
0.12,0.15,0.20,0.25`, and the admission gate required >=12
positive selections, >=5 true-positive results, and empirical
false-discovery fraction <=15% on calibration. The chosen cutoff
was **0.15**, with **14/16 correct positive selections =87.5%
precision** on calibration.

| Calibration (300: 149 same, 151 different) | Original 0.05 | Positive-only 0.15 |
| --- | ---: | ---: |
| Positive decisions issued | **39** | 16 |
| Correct positive / TP | **30** | 14 |
| Incorrect equivalence / FP | 9 | **2** |
| Precision among selected | 76.92% | **87.50%** |
| Same-gold recall | **20.13%** | 9.40% |
| Explicitly abstained | 261 | **284** |

**Independent DEV audit (200: 101 same, 99 different):**

| Audit metric | Original 0.05 | Positive-only 0.15 |
| --- | ---: | ---: |
| Positive decisions issued | **26** | 13 |
| Correct positive / TP | **20** | 10 |
| Incorrect equivalence / FP | 6 | 3 |
| Precision among selected | **76.92%** | **76.92%** |
| False discovery fraction | 23.08% | 23.08% |
| Same-gold recall | **19.80%** | 9.90% |
| Explicitly abstained | 174 | **187** |

The frozen audit-success criterion (at least ten audit positive
decisions **and >=10 percentage points precision gain over baseline**)
**FAILED**. The stricter cutoff only halves selected support, retains
the same empirical 23.08% error fraction and is no improvement in
audited synonym-equivalence reliability. Do not select or retune
another cutoff on this audit; preserve all outcomes.

## Evidence, audit and scientific boundary

- [Original numeric receipt](receipt_WSD017.json): fixed source
  SHA, complete calibration threshold curve, all three arms'
  aggregate correctness/coverage, code/protocol identity and
  explicitly false audit-success flag.
- [Complete source-only case trace](receipt_WSD017_cases.json):
  original IDs, scores, Boolean source labels, positive/abstain choices
  under each arm and every wrong selection. No publisher sentence,
  reader metadata, external model output or private bank question.
- [Independent no-download auditor](audit.py): rederives the ID-only
  partition, threshold candidates and selected policy, case-level
  positive/abstain decisions, total precision, negative failures,
  original fixed trace digest and source identities. Its specific
  post-archive qualification is reported separately after checking.
- The generic `tokenizer_engine.positive_only_gate` API never emits
  False/different meaning, only True or abstain, and requires reviewed
  semantics from a separate model/source to authorize expansion.

Even this source-partition "audit" is **not blind independent
generalization**. All 500 original SweWiC DEV labels existed in
previous WSD014/015 research and the training source/domain,
lemma-disjointness and example selection were not independently
requalified. This model scores *binary usage of a word in two
contexts*, not Swedish compound interpretation, creative metaphors,
idioms, or grammatical synonym replacement. No new model trained or
default method promoted.

## Independent no-publisher audit and closure

[GitHub Actions #49477520453](https://github.com/Hugloss/tokenizer-engine/actions/runs/49477520453)
**SUCCEEDED** on the exact source/test checkout
`d54a8b604a1f0879c47e2a0380119589b0614510`:
**46/46** focused original source, positive-only, WSD015
compatibility and corruption tests passed, including an independently
rederived 300/200 split and complete audit of all three original
positive/abstain policies. The research-ledger suite passed **54/54**
and all **72/72** study directories were reviewed with **zero**
unreviewed. The public numeric receipt remained identical.

The independent auditor reproduced calibration selection cutoff
**0.15** and on the 200-case DEV audit the original baseline
**20 correct / 6 wrong** positive claims and stricter candidate
**10 correct / 3 wrong**. It independently confirmed the
**failed** prespecified audit improvement and parsed **zero
publisher TEST cases**. The first provenance-SHA typo failure
[#49476851223](https://github.com/Hugloss/tokenizer-engine/actions/runs/49476851223)
remains retained separately from the original successful numeric
experiment and later audit.

The [machine verification record](VERIFICATION_WSD017.json) pins
all original and independent Git checkouts, workflow IDs, source
fingerprints, negative results, and permissions boundaries.
The temporary branch CI was removed after verification. No recurring
hosted jobs or model-default changes were introduced.
