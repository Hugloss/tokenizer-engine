# WSD019 — Original SweWiC lexical-exposure and error-strata audit

**Status: original real Swedish source read and descriptive analysis completed,
with no model refit, threshold change or model promotion.** The original
999-case test was previously viewed in WSD006/007/014/015/018; all
strata are **post-existing-test exploratory** and NOT an independent
heldout evaluation or Swedish sense inventory.

## Preregistration and source identity

- [Frozen WSD019 protocol](PROTOCOL_WSD019.md) committed at
  `f41cbe47e724040cf3f4d71a9cbe8dfcd8b0c4d6` **before** code
  implementation or original source execution. Starting main
  `1331b0388c84556cd4da8952b5ca8bbf7a76258a`.
- Original pinned SweWiC 2.0 (Bouma, Språkbanken, 2023,
  DOI 10.23695/cxtk-xe95), publisher CC BY-SA 4.0, complete ZIP SHA256
  `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`.
- [**One original successful publisher source run #49478864550**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49478864550)
  at measured code checkout `4751ef7ac2458779da0144ba7bf0d3f11fb3bfee`, Python **3.11.18**,
  exactly two CPU affinity cores **[0,1]**, hashseed **0**.
- Old WSD005 source-once parser verified and read the complete original
  TRAIN **4,486**, DEV **500**, TEST **1,000** case members exactly
  once each; known original `dev:4/test:455` exact-pair duplicate
  excluded only from previously frozen 999-case clean view. Source
  type/rights and all original JSONL member hashes were validated.
- Original full immutable [numeric and Boolean-flags receipt](receipt_WSD019.json)
  SHA256 `f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7`. It archives only source ID and
  Boolean/ordinal exposure flags for all **1,500 original DEV+TEST
  observations**, aggregate model/paired scores and source byte hashes.
  No original focus word, original publisher sentence, hashed per-word
  identity, external source metadata, private knowledge bank, model
  weights or new predictions are committed.

## Primary original exact-pair-clean 999-case source exposure

Original TRAIN has **1,768 distinct exact NFC+casefolded focal
surface forms**; original DEV has 570, maintained only as an ephemeral
runtime `ExactSurfaceIndex` and **never exported as a word list or
individual word hashes**. An identical original lexeme may appear under
different spellings, and these categories are NOT lemma-disjointness.

| Original focal spelling exposure in TRAIN | Source cases | Word-IDF correct | Char-IDF correct | Same-sense TP word→char | Different-sense FP word→char |
|---|---:|---:|---:|---:|---:|
| Both original observed forms previously seen | **302** | 172 | **178** | 27→28 | 14→9 |
| Exactly one observed form previously seen | **145** | 77 | **84** | 12→12 | 13→6 |
| Neither observed form previously seen | **552** | 293 | **307** | 54→69 | 23→24 |
| **Complete exact-pair-clean TEST** | **999** | **542** | **569** | 93→109 | 50→39 |

This establishes that **552/999** original clean examples have no
exact normalized original focal surface present in TRAIN; it does not
establish unseen lemma families or unseen Swedish semantics.
The original frozen WSD014 character-context method improves correct
decisions by +6, +7 and +14 respectively, not only on TRAIN-seen forms.

## Distinct focal spellings within the original pair

| Original exact focus-form relationship | N | Word-IDF correct | Char-IDF correct | Char-only correct vs word-only |
|---|---:|---:|---:|---:|
| Same normalized observed surface | **452** | 250 | 253 | 24 vs 21 (**+3**) |
| **Different normalized observed surfaces** | **547** | 292 | **316** | 36 vs 12 (**+24**) |

Thus **24/27** net added char-IDF correct decisions occur in pairs
whose two observed focal forms differ. This is a descriptive
association, **not causation**: WSD014's char-IDF grams are computed
from the **surrounding context tokens, with the focal word itself
excluded**. It does NOT directly encode the focal spelling or prove
that a Swedish inflection, compound, metaphor or synonym was solved.
The same-format contrast still suggests a valuable next independent
experiment involving truly held-out lemmas and morphology labels.

The original prior 997 router-eligible-clean views and 500 original
DEV scores were replayed as source-identity controls, with no row
silently discarded. Presence of any focal surface in DEV covers
439/999 original clean TEST cases; this indicates exact surface
reuse across the published development/test sources, not necessarily
contamination of the train-only source model or true lexical
sense identity. A prior exact dev/test *pair* duplicate is already
excluded from the clean view.

## Predeclared interpretation limits and source trust

- The original fixed word-IDF and char-IDF predictors were **not
  retrained, retuned, combined, selected or changed**. No separate
  model accuracy gain is attributed to WSD019.
- Unseen **exact surface form** is weaker than unseen lemma, word
  family, context, meaning, author, source genre or business domain.
- WSD014's archived 500 DEV / 1,000 TEST labels/decisions were fully
  independently source-audited and matched exact original source IDs
  before any descriptive grouping. The complete baseline 999 char
  569, word 542, blend 555 correct were reproduced.
- All source strata, including missing rare groups and the old
  false-positive/false-negative cases, stay in the denominator.
  Small or single-label cells are explicitly flagged rather than
  presenting misleading balanced accuracy.
- This analysis **does not authorize** unseen natural-Swedish WSD,
  automatic synonym equivalence, compound segmentation, metaphor
  classification, grammar rewriting, model/speed promotion or
  prospective held-out performance claims. Independently annotated,
  source-/lemma-disjoint Swedish meaning examples remain necessary.

## Independent source-free reproducibility

[Independent auditor](audit.py) and [corruption tests](test_audit.py)
reconstruct every original model confusion and paired-result stratum
from only the above **original redacted exposure flags** and prior
WSD014 public Boolean trace. They verify the complete original
receipt, immutable source code Git blobs, all 1,500 source IDs and
all historical model decisions without re-downloading publisher text.
They **cannot independently reproduce the focal-surface membership
flags without opening the original publisher ZIP**. Those memberships
were source-verified in the original job, while the independent
auditor verifies their immutability and the statistics derived from
them. This limitation is explicit in the machine verification
record, not hidden under a misleading 'independent lexical audit'
claim.

## Source-free auditor verification and administrative collision

The completed original 500+1000 source-flag receipt was immediately
committed without editing its original full SHA256
`f994f5d8be7f5772305ed4ea8288ada9dfb6c90b341cc29fa28a7521ee1d40e7`.

[Incidental workflow #49479214668](https://github.com/Hugloss/tokenizer-engine/actions/runs/49479214668)
**FAILED** before original publisher execution at the research ledger:
the previous preflight-only record had not yet been updated to its
measured research assessment. Its source-only unit/source checks
passed and **it did NOT rerun the original publisher ZIP**.
That review was corrected to supported
`real_pairwise_provisional` without altering original model evidence.

[First original no-source audit #49479295596](https://github.com/Hugloss/tokenizer-engine/actions/runs/49479295596)
**FAILED** because one corruption unit test attempted to replace an
original source-exposure value with the **same** value already
recorded. The test did not actually tamper with evidence. The test
case was corrected to choose an alternate category deliberately;
no original publisher source, saved flag, original model decision,
new observation, metric, implementation or previous receipt changed.

[Repaired original no-publisher audit #49479454573](https://github.com/Hugloss/tokenizer-engine/actions/runs/49479454573)
**SUCCEEDED**: independent original source/whole-receipt/1,500-flag
corruption controls **15/15**; WSD020 original source-neutral exposure
unit tests **14/14 at each hash seed 0 and 123**, prior WSD014 redacted
archive **10/10**, original WSD005 preflight **11/11**,
research ledger **54/54** over **74/74 reviewed study directories**,
and the entire selected package standard-library suite **540/540**,
**zero failures, errors or skips**. Three named optional PyTorch
modules were **not run**, not represented as a passing neural suite.

Separately merged [source-gap WSD019 PR #104](https://github.com/Hugloss/tokenizer-engine/pull/104)
uses the same WSD019 label for **a different source-boundary fix**.
This original lexical-exposure study is therefore **administratively
WSD020**. The preimplementation WSD019-labeled protocol, source code,
original WSD019-named receipt and 1,500 outcome flags are untouched;
the explicit [identity amendment](AMENDMENT_WSD020_01.md) and
[canonical WSD020 evidence](RESULTS_WSD020.md) link the original SHA
without inventing a second experiment.

The original source-verified membership decisions cannot be
independently reconstructed without original publisher focus forms;
the separate no-network auditor verifies the *integrity and all
arithmetic of immutable redacted original flags*, not those
membership labels de novo. No model gain or source-/lemma-disjoint
independent accuracy is claimed.

## Canonical WSD020 completion note

The immutable original WSD019-labelled lexical-exposure experiment
is referred to publicly as **WSD020** to avoid collision with the
unrelated [WSD019 source-gap PR #104](https://github.com/Hugloss/tokenizer-engine/pull/104).
The original protocol and complete `receipt_WSD019.json` remain
byte-for-byte identical. The [canonical WSD020 outcome](RESULTS_WSD020.md)
and [Amendment 01](AMENDMENT_WSD020_01.md) preserve full aliases.
Final source-free [#49482200430](https://github.com/Hugloss/tokenizer-engine/actions/runs/49482200430)
passed **21/21 source/canonical receipt checks**, full **80**
reviewed studies and **585/585** standard-library package tests.
No publisher acquisition, model refit or new test was run.
