# Morphology family partition (proposal, no gold score)

Before C7/C8 evaluation, use `experiments.morphology_partition.propose_family_partition`
with the source-owner-approved original bytes and **an explicitly reviewed prior
exposure inventory**. Until that gate is met, exercise fictional inputs only
for qualification. Separately approved source-development diagnostics may
use a documented partial prior-exposure inventory; their reserved arm remains
unscored and cannot qualify an independent holdout.
The planner shares the source layout and normalized connected-family calculation
with `morphology_source_preflight`; it does not download data or produce an
acquisition or qualification receipt.

- Before observing predictions, select and record a seed and intended heldout
  percentage (integer 1–99). Assign whole connected families by a deterministic
  hash threshold; this is a family fraction, not a guaranteed row fraction.
- Any component touching a supplied prior-exposure word is excluded. The
  supplemental derivations contribute grouping edges only, not additional gold.
  The private membership lookup returns `None` for words outside the observed
  graph. A nonmatch or empty exposure list is not proof of independence.
- The aggregate report binds exact input SHA-256 pins, normalized exposure
  digest, split parameters and all family assignments; it records unmatched
  exposure, physical/unique row counts and empty arms. It never asserts that
  a holdout is verified. Keep membership and input lists outside Git.
- The partition is **not the gold cohort**. Next independently review exact
  source/permission/receipt, prior research exposures, feature mapping, ambiguous
  and unsupported rows, distinct-lexeme pairs, and the final candidate/lexicon
  configuration. Do not construct the inference lexicon from heldout answers.
  A supplied independent citation-form lexicon must have no heldout form→base
  mappings; report known-base coverage separately. Confirmatory C7/C8 scores and the paired
  compound split guard remain unqualified until those independent gates are met.

Verification: `python -B -m unittest experiments.test_morphology_source_preflight
experiments.test_morphology_partition` from the checkout (single command line).
Fictional regression controls cover exposure bridges, duplicates, empty arms,
canonical normalization, exact source pins and deterministic assignment.

## 2026-12-30 primary-original receipt and preflight checkpoint

[data-acquisition #608](https://github.com/Hugloss/data-acquisition/pull/608)
merged at `e8aba97cbf363cd00484a12624b5d169ef38ee1a`. Its native
morphology adapter resolves only the selected C7/C8 originals using the
reviewed index checkout, immutable publisher links and exact byte pins.
Four new and 158 focused tests passed on two CPU cores; no hosted run.
The two previously observed publisher originals were separately reused
and verified through the source owner's generic verified-byte acquisition
path, **not** presented as a fresh download or native index-checkout run.
Existing connector-fetched catalog blobs matched the actual reviewed
index commit `8841187ce3c8c1f8829bdb30592b764c6c7acacd` (register blob
`ef572b8978269a1d6c071356f43d700afc3558c9`, intake blob
`5c550f652fd6cecc7a44924de7e327efcf48b1ec`). The index was not available
as a genuine native checkout in this environment. No private originals
or full receipts are committed.

| Source | Primary bytes verified | SHA-256 of private caller-pinned receipt |
| --- | ---: | --- |
| TOK-D096 (C7) | 4,590,664 | `8a7b1538c5062e0d35ceb28ca90dcfd4f3e544229cac6919e39939d2533c2d8c` |
| TOK-D097 (C8) | 302,907 | `fd83de4de50d972f99c52edab7b7d2fda5ba800047dce7d77244bd9f7018519d` |

Both receipts have downloaded=false, catalog_independently_attested=false,
rights_independently_authenticated=false and training_authorized=false.
The continuation instruction was interpreted narrowly as permitting this
private noncommercial evaluation scope with aggregate outputs only, not
licensing advice, permission for other sources, training or redistribution.
The unselected UniMorph derivation supplement was excluded entirely.

Primary-source-only preflight using exact main preflight blob
`70e4e187af5c18f36638223a3fbf874d5dc47d4c` on two cores:

| Diagnostic | Result |
| --- | ---: |
| Inflection physical / unique rows | 131,697 / 130,338 |
| Inflection forms / lemmas | 98,413 / 12,520 |
| Ambiguous surfaces / multiple-lemma surfaces | 18,984 / 2,888 |
| Derivation physical / unique rows | 9,244 / 9,244 |
| Normalized derivation targets / multiple-relation targets | 8,990 / 249 |
| Observed family components / nodes | 11,021 / 106,445 |

This is a source diagnostic, not independent gold, a partition or an
accuracy score. No inference lexicon or test answers were constructed.

Remaining qualification order for #158 and #159:
1. On a genuine reviewed data-index checkout, invoke
   `data_acquisition.morphology.acquire_morphology` with matching register
   and selection SHA-256 pins, using the existing exact originals if retained;
   save the resulting native receipts outside Git. Repeat acquisition only
   if the originals are unavailable. Keep source-specific scope evidence.
2. Build and independently review the prior-exposure inventory (including
   roots, lemmas, forms and compound constituents from prior research and
   overlapping Wiktionary views). Do not use an empty inventory to assert
   independence. Do not include the unselected supplement in scoring.
3. Independently review a citation-form lexicon with no heldout answer
   mappings; freeze supported feature/relation mapping, ambiguity and
   exclusions, family-disjoint gold, distinct-lexeme pairs, analyzer/lexicon,
   baseline and compound-split guard before running inference.
4. Use the existing native morphology evaluation and receipt machinery,
   report C7 accuracy and false merges plus C8 derivation accuracy and
   paired split guard, and retain aggregate and unsuccessful results.
   Close only when the corresponding independent qualification exists.

## Source-case proposal v1 (freeze before model inference)

`experiments.morphology_source_cases.propose_source_cases` projects the
source schemas into task labels without a lexicon or predictions. It returns
a private proposal and an aggregate report. This protocol is deliberately
not a general grammar or gold adjudicator.

- C7: from UniMorph noun labels project number and definiteness (both
  nominative and genitive; case is not scored); finite indicative and
  subjunctive verb labels project tense (voice, mood and number are not
  scored); adjective labels project degree (positive, comparative,
  superlative, not agreement). Unsupported/nonfinite bundles remain
  counted; do not score them as if they were finite tense.
- C8: use MorphyNet source-to-target suffix edges in reverse analysis
  direction (derived form → base), retaining the raw suffix label. Prefix
  rows are outside the declared suffix task and are counted. Do not select
  only suffixes or POS that the current analyzer supports. Nonliteral
  suffix labels are retained, not repaired to match the model.
- Group original rows by NFC/casefolded target surface only to detect
  aliases; do not rewrite exact forms. Citation identities, unsupported
  or conflicting readings and different exact spellings/POS are counted
  as exclusions. Equivalent projected feature bundles collapse only when
  exact surface/base/POS and projected features agree. A supported reading
  mixed with an excluded reading is not silently selected.
- Return separate task/arm case tuples via `proposal.proposed_cases` with
  the primary-only `Partition`. Same-spelling overlap between tasks is
  reported, not shuffled into a duplicate combined cohort. A foreign
  source pin, inconsistent family arm or missing member is rejected.
  The independent reviewer must still freeze the real exposure inventory,
  citation lexicon, ambiguity/feature decisions, distinct-lexeme pairs,
  model/compound settings and gold before scoring. No labels or member
  maps in Git; only privacy-reviewed aggregate counts.

This is a fixed-dimensional source projection, not full morphological
tag accuracy. The proposed cases do not grant rights, establish a
held-out cohort or determine labels by predictions.

### Verified checkpoint (2026-12-30)

The earlier native checkout blocker is superseded. The complete exact index
Git snapshot at `8841187ce3c8c1f8829bdb30592b764c6c7acacd` was restored
from GitHub Git objects: 358 tracked paths, 357 unique byte-verified blobs,
63 tree objects, and the original signed commit object. Two Windows-1252
text blobs were losslessly restored from connector transcoding and matched
their original Git object IDs and byte lengths. The checkout has shallow
history but its complete tracked tree is present; Git fsck, clean worktree
and the native `read_index_snapshot` full tracked-file byte audit passed.
This does not claim independent local GPG key verification.

The merged data-acquisition adapter was invoked for both selected primary
originals using that verified checkout, exact catalog/register/selection
pins and the narrow previously recorded scope. Both existing originals
reverified and both native receipts were saved outside Git. Their SHA-256:

| Source | Native selection receipt digest |
| --- | --- |
| TOK-D096 | `2bafa282f1f793c75340c430f0a11798278be43574ad2ea018ad139d1c5b6ca1` |
| TOK-D097 | `d47238af7c97e1329616dfdb524300ef6fe94a2112e52b4efd4ad328908b1b3c` |

Both report downloaded=false, rights_independently_authenticated=false
and training_authorized=false. The acquisition machinery and its
catalog-selection check are complete; the byte receipt itself remains
caller-pinned evidence, not rights attestation or gold.

Primary-source-only projection (two cores, no scoring):

| C7 normalized surface disposition | Surfaces | Physical source rows |
| --- | ---: | ---: |
| citation_identity | 11,547 | 18,590 |
| mixed_exclusions | 637 | 1,611 |
| proposed | 71,801 | 86,370 |
| unresolved_readings | 5,760 | 15,993 |
| unsupported_bundle | 8,668 | 9,133 |
| Total | 98,413 | 131,697 |

| C8 normalized surface disposition | Surfaces | Physical source rows |
| --- | ---: | ---: |
| identity_edge | 1 | 1 |
| prefix_out_of_scope | 1,837 | 1,842 |
| proposed | 6,906 | 6,906 |
| unresolved_readings | 246 | 495 |
| Total | 8,990 | 9,244 |

The projection collapses 14,079 equivalent distinct inflection rows
only on the declared dimensions. There are 146 proposed surfaces shared across
tasks; score the two cohorts separately. Private proposal commitment:
`59084c4ec6748d6a78dd8620f223c70ee4d0b06908a12200ba382fc660a08ec6`. No exposure inventory or family partition was
fabricated, no test answers passed to an analyzer, and no scores produced.
Remaining gates are independent exposure, citation-lexicon and gold/control
review plus frozen analyzer and compound configurations, then measured
C7/C8 evaluation. Keep #158 and #159 open until that evidence exists.

Focused test command:
`PYTHONPATH=src taskset -c 0,1 python -B -m unittest experiments.test_morphology_source_cases experiments.test_morphology_source_preflight experiments.test_morphology_partition -v`.
13/13 passed in the exact-blob focused checkout (not a full tokenizer test suite).


## SAOL citation-only development diagnostic (2026-12-30)

The user explicitly approved SAOL 14 for the local private noncommercial
citation-form/POS lexicon and aggregate metrics only. The publisher declares
CC BY 4.0; this is recorded provenance, not an independent rights opinion.
At [data-index #512](https://github.com/Hugloss/data-index/pull/512),
the exact SAOL original was pinned. [data-acquisition #613](https://github.com/Hugloss/data-acquisition/pull/613)
reverified it through the native adapter against the complete signed index
commit `afc602e2f92b803fbeab0aa6c3db13238ea1a5a9` (361 tracked paths).
The original was 39,839,017 bytes; its native private receipt SHA-256 is
`3ff38c05f1eb59f35dab4006a06af237b343c8ba188ecb3232bddf3da2ab5565`.
No source bytes or complete private receipts were committed.

[Aggregate diagnostic](../experiments/morphology_development/receipt_20261230.json)
at producer `02fa268e5ccbf792a61651212625723c7f48e686`:
SHA-256 `2e1dfef28ff1c5e09eadbe34935bc94ae37fcbe4f3313553f21fa20a7cce60de`.
115,573 citation entries retained from 126,900 rows. Only the two approved
fields enter the projection; no explicit inflection paradigms or real
frequency weights. Freeze before scoring: seed 20261230, 20% reserved
families, uniform relative evidence weight 10, baseline default compound
settings and unique-derivation abstention veto. Partial prior exposure
inventory: all alphabetic AST string constants from the six exact authored
test files pinned in the aggregate diagnostic (176 distinct exact strings,
62 normalized matches, 38 excluded observed families). This deliberately
overincludes incidental labels; it is incomplete for historical research.
8,784 development families and 2,199 reserved families. **No reserved
family was scored**, and no distinct-lexeme pairs were independently
adjudicated. No use of the supplemental derivation data.

| Development diagnostic | Result |
| --- | ---: |
| C7 base accuracy | 15,875 / 56,882 (27.91%) |
| C7 exact projected feature accuracy | 6,465 / 56,882 (11.37%) |
| C7 unknown / ambiguous | 39,751 / 573 |
| C7 known base / known surface | 45,536 / 216 |
| C8 base and exact accuracy | 264 / 5,466 (4.83%) |
| C8 unknown / ambiguous | 822 / 0 |
| C8 known base / known surface | 4,483 / 4,365 |
| C8 baseline top split / veto top split | 226 / 113 (4.13% / 2.07%) |
| Paired introduced / removed splits | 0 / 113 |
| C7 independently reviewed false merges | unavailable (zero reviewed pairs) |

19.668 seconds scoring on two CPU cores. 53 focused offline tests passed,
including acquisition-independent authored eval/receipt checks and compound
checks. An initial command error and an incomplete focused checkout (missing
an unchanged receipt dependency) were corrected before all final tests passed;
no full tokenizer suite or hosted CI was run.

**Negative, nonconfirmatory result:** current C7 suffix mechanisms are weak;
known bases alone do not ensure correct features or recovery. C8 exact-lemma
priority preserves lexical identity but prevents a derivation prediction for
known derived citation forms (4,365 development targets known). Investigate
a task-specific derivation query independent of lexeme identity, while
preserving C7 false-merge protection. The veto suppresses half of observed
top splits by construction; without reviewed genuine compound controls one
cannot conclude they were incorrect splits or approve the veto. No rule
tuning or production promotion occurred. For qualification, finish the
independent prior-exposure inventory, adjudicate gold and distinct-lexeme
controls, freeze a confirmatory configuration, and score previously
reserved eligible families only after independent review. Issues #158 and
#159 remain open, not blocked on SAOL acquisition or user scope approval.


### Task-specific queries — development comparison, same frozen cohort

The original combined query remains unchanged. Explicit inflection query
retains exact-lemma and attested-paradigm priority, omitting derivation-only
hypotheses; explicit derivation query decouples a candidate derivational
relation from lexical identity. It reuses the same rules and never asserts
meaning equivalence. Neither mode was selected or fitted against reserved
families. The new authored tests use existing previously exposed examples.

[Second aggregate diagnostic](../experiments/morphology_development/receipt_20261230_task_queries.json),
producer `3b60407ab6e72a01659d35fe6803b804f02c0588`, SHA-256
`a888bc0ee550115b6f847ffe894702f91207dcb2436e1134acac91112d313057`.
Reverified all source and receipt pins, original private freeze, proposal,
citation projection and family partition. On two CPU cores the combined
query replay matched **every prior metric and metadata field** exactly.
Only the opt-in task query and corresponding derivation veto input changed.

| Development measurement | Combined | Task-specific |
| --- | ---: | ---: |
| C7 base correct / 56,882 | 15,875 (27.91%) | 15,900 (27.95%) |
| C7 exact correct / 56,882 | 6,465 (11.37%) | 6,490 (11.41%) |
| C7 unknown / ambiguous | 39,751 / 573 | 39,767 / 548 |
| C8 exact correct / 5,466 | 264 (4.83%) | 1,452 (26.56%) |
| C8 unknown / ambiguous | 822 / 0 | 3,933 / 0 |
| Paired baseline / veto splits | 226 / 113 | 226 / 113 |

C8 adds 1,188 exact correct cases (+21.73 percentage points, 5.5x correct
count); explicit derivation query correctly treats lexical identity alone
as not a derivation prediction, so abstentions rise. C7 gains 25 exact
correct cases; modest and not a qualification. No additional veto splits
are prevented in this setup. Both veto comparisons lack reviewed genuine
compound controls; neither establishes safe production suppression. No
reviewed C7 distinct pairs; no holdout, training, or production promotion.
56/56 focused regression tests passed (22 experiment, 26 morphology,
8 compound). Combined score replay 13.148 s, task-specific score 17.973 s.
The next qualification still requires complete independent exposure and
gold/pair adjudication, including genuinely non-derivational control
surfaces for precision and split preservation. Preserve the reserved arm
until that review, and do not claim independent accuracy from these
development metrics.


### Productive rule profile — development comparison, same frozen cohort

The explicit `rule_profile="productive"` adds reversible productive
inflection transformations (plural definiteness, genitive composition,
finite verb and positive/superlative adjective endings), plus derivation
suffix families constrained by exact base and known target citation POS.
The bounded default is unchanged. No dictionary forms/answers were stored
in the rules, no frequencies or paradigms were inferred from gold, and
ambiguous bases/features remain ambiguous. In particular -en/-n cannot
generally resolve number without declension/gender evidence; vowel-final
noun -n retains both definite and indefinite-plural readings. The
evaluation still measures only the projected number/definiteness, tense,
degree and suffix dimensions, not full tags. See the [Swedish grammar
reference](https://www.lysator.liu.se/language/Languages/Swedish/Grammar.html)
for language-level morphology, not source gold.

[Third aggregate diagnostic](../experiments/morphology_development/receipt_20261230_productive.json)
at producer `0b13c79c2adffc35c7247628e9690db97ca96a45`,
SHA-256 `575e9d81d5a7a21244b9122e90851eb175df18d1860fd1ee38b1a86e36a34cd6`.
All original source/receipt/proposal/partition/citation pins reverified;
bounded task-query replay matched every prior metric/metadata field exactly.

| Development measurement | Bounded task query | Productive task query |
| --- | ---: | ---: |
| C7 base correct / 56,882 | 15,900 (27.95%) | 35,483 (62.38%) |
| C7 exact correct / 56,882 | 6,490 (11.41%) | 24,621 (43.28%) |
| C7 unknown / ambiguous | 39,767 / 548 | 15,977 / 4,457 |
| C8 base correct / 5,466 | 1,452 (26.56%) | 2,726 (49.87%) |
| C8 exact correct / 5,466 | 1,452 (26.56%) | 2,675 (48.94%) |
| C8 unknown / ambiguous | 3,933 / 0 | 2,484 / 111 |
| Paired baseline / veto splits | 226 / 113 | 226 / 113 |

C7 exact adds 18,131 cases; C8 exact adds 1,223. Ambiguity increased
substantially: that is an explicit negative trade-off rather than a
reason to pick unsupported bases by frequency. No additional veto
benefit was observed; known true-compound controls remain required.
The source development scores do not establish precision on negative
examples. 63/63 focused local tests passed (22 experiment, 26 morphology,
8 compound and 7 new productive controls); two CPU cores, 12.495 s
baseline replay and 12.700 s candidate scoring. No hosted checks or
full suite. No independent false-merge score, heldout scoring, training
or production promotion. These results guide the next profile review,
not issue closure.

### Expanded exposure audit and external source controls (2026-12-30)

The [freeze receipt](../experiments/morphology_development/receipt_20261230_controls_freeze.json)
and [scored receipt](../experiments/morphology_development/receipt_20261230_controls.json)
bind the pre-inference selection to producer
`54c71975df028869c44a7d9902f03ec8245f5d46`.
The private freeze SHA-256 is
`e3c4a80a74818ce20e2755581b18ab1497b283b17389be2229b04cfc798a557a`;
the freeze was also recorded on PR #187 before inference (comment
8230599028). The scored aggregate SHA-256 is
`60671367b2940dd8090521a00afaeaef276752a669bc0c7dece39bb2e47466fd`.

The exposure scan covers every Python file under src, tests and
experiments (693) and Markdown file under docs and experiments (443) at
`24ba4075d43da6b54c224aa91c5de628e2eb6239`, plus ten new or changed
Python/Markdown paths at `515af250e4820a2bb66aa25140a09d8e112a5306`
relative to that base and two replacement Python paths at the producer.
Every Git blob SHA and byte length was checked; no AST parse failures.
The scan conservatively includes alphabetic substrings of source text
and decoded string literals. All exposed family members are excluded;
no held-out word becomes development. It is not a history audit of
deleted files, generated datasets, or private previous experiment
inputs. Reproduce the inventory using the exact trees and selections
above and `authored_exposure`; supply each private receipt and exact
original source through `prepare_development`, then
`narrow_proposed_partition`. The two protected source proposals remain
unreviewed and unscored:

| Proposal | Development remaining | Reserved remaining |
| --- | ---: | ---: |
| C7 inflection | 48,345 | 11,914 |
| C8 derivation | 4,203 | 989 |

14,119 development words and 3,909 reserved words were newly excluded;
8,027 development, 1,016 excluded, and 1,978 reserved families remain.
These are proposals, not admitted gold.

**Source-independent controls.** Sandström & Rosenberg (2026),
[DOI 10.1007/s11525-026-09462-9](https://doi.org/10.1007/s11525-026-09462-9),
Table 7, data-index TOK-D074 (Hugloss/data-index#514), supplies author
condition labels for 64 compound, 32 pseudo-compound and 32 orthographic
related-prime/target pairs. The pinned publisher-rendered lines 741–928
(not original PDF bytes) include one struck row, which is excluded.
No participant data obtained. Use `published_stimuli` and
`freeze_external_controls` with the original partition (not narrowed)
and the expanded exposure words; filter invalid alignment, known
exposure, primary prime overlap and excluded/reserved constituents.
The strict subset has no constituent in the primary graph. The original
source rows and per-row predictions are not in Git. These annotations
are external to the analyzer, but historical independence is not
verified. Cohort selection was frozen before prediction.

Configuration: SAOL 14 citation form/POS only, productive profile,
explicit task queries, compound relative weights 10.0 for supported
citation words 2–128 characters; default compound baseline versus
unique derivation-query veto. Use `project_citation_lexicon`,
`MorphologyAnalyzer`, `TaskQuery`, `CompoundTokenizer`, `DerivationVeto`
and `evaluate_external_controls` from the exact producer. Both
cohort commitments and the private source/receipt digests were
reproduced before inference. Two CPU cores.

| External-prime cohort | N | Baseline split | Candidate split |
| --- | ---: | ---: | ---: |
| Genuine compounds | 8 | 0 | 0 |
| Pseudo-compounds | 2 | 0 | 0 |
| Orthographic controls | 6 | 0 | 0 |

All 8 distinct-lexeme pairs resolved (zero false merges); the strict
subset consists of 2 orthographic pairs, both resolved (zero false
merges). No strict genuine compounds or pseudo-compounds survived.
Both baseline and candidate recognized 0/8 exact true-compound
boundaries; no introduced/lost boundaries, but **not a preservation
success**. Derivation analysis abstained on all 8 negative controls.
Small coverage and zero true-compound recognition are negative evidence;
do not infer production safety, precision, or generalization. All
empty strict denominators are null rates.

Remaining closure conditions: independent historical exposure review
(including previously used CoDeRooMor and SweWiC where authorized and
recoverable); independently reviewed positive inflection/derivation
labels and sufficiently supported distinct-lexeme and true-compound
controls; freeze final gold independently of development and score
without changing rules after seeing results. CoDeRooMor's prior approval
is EXP063-only, not authorization for this new reuse. No held-out
primary predictions, training, or production promotion. The committed
receipts and source-independent control mechanics do not close #158 or
#159 on their own.

### Frozen historical-exposure replay and publisher-reference holdout (2026-12-30)

The operator separately authorized exposure-only recovery of the exact
CoDeRooMor v.01 and SweWiC 2.0 originals (data-index #516). Neither
dataset supplies new gold, lexicon features, training material or
publisher records to Git. Reuse the historical WSD005 archive parser
and native acquisition receipts. Replay all lexical fields from both
CoDeRooMor views; all train/dev/test context and focus words and lexical
sense IDs from SweWiC; union with the prior exact authored-source screen.
Remove whole observed graph families without moving any word between
development and reserved arms. No raw publisher vocabularies persist.

Before inference, the source-only review in
`experiments/morphology_heldout.py` reconciles each reserved case with
literal source base/feature or base/suffix labels and the original
source graph. Nonalphabetic or non-NFC lexical units are excluded,
counted, and not silently normalized. Retain the source's supported
feature dimensions and nonliteral affix labels; do not filter according
to implemented productive rules or candidate accuracy. Source references
are the frozen UniMorph Swedish and MorphyNet Swedish labels, not
independent re-annotation by Swedish linguists. Both share Wiktionary
ancestry; this test measures agreement with source annotations on
families disjoint from recorded prior development/exposure, not
absolute novel roots or two independent source votes.

Distinct-lexeme pairs are made from independently labelled source
inflection forms, not invented negatives or predicted stems. Require
same source POS, different source lemmas and different observed family
components, and either a single edit or a common three-character
prefix with length difference at most two. Prefer edit-one cases;
commit to deterministic hash ordering and at most one pair per
family. Report selected support and conditional false-merge error
rates by stratum and overall, with abstentions visible. This is
source-defined lexical-identity ground truth, not a semantic synonym
or sense judgment.

Precommit bounded and productive task queries on the same gold
reference, fixed SAOL citation/POS-only receipt, same uniform relative
compound weights and fixed compound defaults. The unique
derivation-query veto is paired with the baseline for each profile;
maximum allowed net split increase is zero. Score once without rule
selection or additional fitting; report both profiles, aggregate
source-level metrics, and retain negative results. No promotion or
change to production defaults. Any fresh compound controls must be
frozen independently; the earlier study controls are not fresh
holdout data after their digest was scored. The exposure replay,
reference label review and freeze must be recorded before predictions.

Full historical independence across unavailable deleted files cannot
be established. The scope is the prior exact authored-tree inventory
and exact historical publisher releases we can now reconstruct;
review the experiment ledgers for additional sources and distinguish
publisher-reference accuracy from individually expert-adjudicated gold.

**Additional pre-inference exposure review.** The previous authored scan
covered Python/Markdown under selected paths, not all tracked fixtures.
The updated protocol adds exact remaining Git blobs at the original base
(including benchmarks, JSON/JSONL, historical compressed receipts and tool
source), plus latest changed files at the producer revision. Decode
bounded gzip/XZ/base64 and escaped JSON/Python strings without executing
them. Scan all tracked text words, not only fixture labels. This closes
the known current-tree inventory gap without claiming deleted history.
The resulting exclusion set can only remove members of the original
arms, never reassign or replenish reserved cases. Record exact input
tree and aggregate commitments before scoring.

**Frozen receipts and result.** The final producer was
`aa29850339e2e2e0a5c25729af0ca936dc9ea636`, with data-index approval
merge `b212e7860cb8ea8db4f4627832ac972a3e1b5f43`. Exact prior source
bytes matched their pins; all 1,435 blobs of the earlier base and
19 changed producer paths were audited (1,450 current tracked paths
verified byte-for-byte; 27 compressed fixtures decoded). The exposure
union contains 41,760 normalized tokens. The final partition has 1,095
reserved families, 5,839 C7 and 295 C8 proposals; 317 and 2 nonlexical
or non-NFC units excluded respectively. No family moved between arms.
The prior author-labelled study has zero fresh controls after exclusions.

- [Pre-inference freeze](../experiments/morphology_development/receipt_20261230_reference_freeze.json):
  SHA-256 `993936dee7ee9dabfa9d054a48145029310b7e32a4ed5944b0c276f7d9161dea`,
  cohort SHA-256 `ed8c72aff32ff99c01ada466d01e6f2fb2803f100ba69f5878e55c66546a43ed`.
  Posted in PR #188 comment 8231392433 before scoring.
- [Scored reference receipt](../experiments/morphology_development/receipt_20261230_reference_score.json):
  SHA-256 `ed119e2fff57b359b2baa80bc58461c69798df9c090f070fe5453bdba5a7211f`.
  Exact source, exposure, partition, label, pair and SAOL projection freeze
  independently reconstructed in a second process before running the
  fixed comparison. No test cases were used to select the profile.

| Held-out publisher-reference measurement | Bounded | Productive |
| --- | ---: | ---: |
| C7 exact / 5,522 | 534 (9.67%) | 2,183 (39.53%) |
| C7 base / 5,522 | 1,545 (27.98%) | 3,325 (60.21%) |
| C7 unknown / ambiguous | 3,924 / 22 | 1,774 / 371 |
| C8 exact / 293 | 73 (24.91%) | 135 (46.08%) |
| C8 base / 293 | 73 (24.91%) | 140 (47.78%) |
| C8 unknown / ambiguous | 217 / 0 | 137 / 7 |
| Distinct-lexeme pairs resolved / 157 | 12 | 58 |
| False lexical merges / resolved | 0 / 12 | 0 / 58 |
| One-edit pairs resolved / 9 | 1 | 3 |
| Shared-prefix pairs resolved / 148 | 11 | 55 |
| C8 paired baseline / candidate splits | 15 / 9 | 15 / 9 |
| Introduced / removed splits | 0 / 6 | 0 / 6 |

The productive profile has 37% resolved-pair coverage, not 100%;
unresolved pairs are not correct rejections. Lower unknown counts come
with increased ambiguity. The paired split guard passed both profiles
(net -2.05 percentage points on actual source-labelled derivations).
This completes the source-reference accuracy and paired guard
measurement specified in #158/#159; there is still no fresh positive
compound-boundary preservation result or evidence for production
promotion. Both profiles remain unmodified; no training was performed.
The available publisher labels are independent of these predictors
but not individually expert-reannotated; their shared Wiktionary
ancestry and unobservable deleted historical data limit the scope.

**Verification and retention.** 45 focused tests passed on two cores.
A reconstruction-only full test attempt with missing fixture files
reported 14 errors, then six after restoring data files. After restoring
all exact tracked producer files, the non-PyTorch main suite ran
880/880 tests successfully. Three optional PyTorch test modules were
excluded because PyTorch is not installed; no hosted workflow or full
neural-suite pass is claimed. The exact changed-file bytes and all other
tracked producer files were compared to Git blob SHA-1 and length.
[Deletion receipt](../experiments/morphology_development/receipt_20261230_exposure_deletion.json)
SHA-256 `00a052d3d904faccc521f11ab0681bd371376b6bc4a94e2351ffde2cfd7ce9f1`
records deletion of the two replayed CoDeRooMor originals and the one
SweWiC ZIP after the freeze was reproduced. No derived vocabulary
was written; native receipts remain private. All aggregates remain in Git.

The [post-run replay adapter](../experiments/morphology_heldout_campaign_20261230.py)
parameterizes the original orchestration (private root supplied as
`MORPHOLOGY_PRIVATE_DIR`, exact input receipts/manifests required).
It imports without executing any experiment, reconstructs the freeze
by default, and refuses scoring if a score receipt already exists.
It is stored after the run for audit convenience and is not the
original producer commit. Any authorized audit replay requires exact
source bytes and matching original receipts; no need to rerun to
recover these results.

**Issue settlement boundary.** The original #158 completion criterion
is reporting gold/reference accuracy and false-merge error on actual
held-out pairs, and #159 is reporting derivation reference accuracy
and the real-data paired split guard. Both measurement criteria now
have a receipt independent of model predictions and recorded
development families. The earlier closure checklist also included
the stronger genuine-compound preservation and production qualification
gate; that gate is not met. It is explicitly tracked by
[#189](https://github.com/Hugloss/tokenizer-engine/issues/189), including
limited pair coverage, missing fresh positive compound controls,
increased ambiguity, and the need for fresh label review before
promotion. Closing the evaluation tasks does not certify production
performance or fully adjudicated linguist gold. Do not silently relax
the production gate or reuse the already-scored holdout for tuning.
