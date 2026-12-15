# WSD017 — Positive-only equivalence gate with abstention (source-free replay)

**Preregistered on 2026-12-15 BEFORE implementation or any partition
outcome measurement.** Starting main `06aa598ef50a5102c43a515426083767730eb9cb`.
Separate from concurrent [WSD016 PR #98](https://github.com/Hugloss/tokenizer-engine/pull/98)
which learns additional word+character features. WSD017 uses **unchanged**
already-audited WSD014 character scores and does not change model weights,
WSD015 policy, source data or any WSD016 files.

## Scientific objective

The WSD015 DEV-only cutoff increased Swedish same-sense recall, but raised
false equivalence predictions (39→101) and lowered test specificity
(92.18→79.76%). For synonym-related consumers, a wrong **positive**
"same meaning" claim can be more dangerous than leaving a pair undecided.

Study a **positive-only** policy: return `same` ONLY for qualified high
character-similarity scores; return `abstain` otherwise. Do not output
`different` as a negative sense judgment. Preserve original source text
and reviewed WSD003 synonym safety rather than authorizing rewrites.

## Frozen source

Use WSD015 already-merged original, independent-audited
`experiments/swewic_recall_guard/receipt_WSD015_cases.json`.
Take its **500 DEV** case IDs, Boolean same/different labels, and immutable
numeric `dev_score` only. Require original
`dev_trace_sha256 = 8c3cdee0d917c227094c9ca7910b03320c0870cbd55c4983dca8eb9`
and WSD015 source audit to pass, and preserve complete dev row count and
250/250 gold balance. No original publisher contexts, pretraining,
third-party weights or additional source download. The WSD015 1,000 TEST
rows are **NEVER parsed or scored** in WSD017.

This is a numerical secondary experiment on **already-exposed 2026-12-15
DEV gold**. Even the audit partition below is not genuinely blind or
publisher-/lemma-/source-disjoint; report all evidence as exploratory
developer data only, not a population-safe synonym precision estimate.

## Frozen ID-only partition

For each DEV case ID, compute SHA256 UTF-8 of
`WSD017-calibration-v1|` concatenated with the exact ID. Sort ascending by
the full 64-character hexadecimal digest, tie-break by exact case ID.
First **300** records become *calibration*, remaining **200** become
*DEV audit*. This partition uses no gold, score, text, frame or lemma
metadata and does not permit salting/tuning after results. Both partitions
must have at least 75 same and 75 different labels, or **fail qualification**
without modifying the partition.

## Calibration-only positive-cutoff selection

Candidate grid, frozen: `(0.05, 0.06, 0.07, 0.08, 0.09, 0.10,
0.12, 0.15, 0.20, 0.25)`. For each threshold, select only rows with
score >= cutoff; all other rows abstain. A candidate qualifies if:
- selected count >= **12** out of 300 calibration cases;
- observed **FP / selected <= 0.15** (precision >= 85%);
- TP positive support >= **5**.

Select max **TP**, then max **precision**, then highest **cutoff**.
If none qualifies, policy **abstains on everything**, with zero coverage;
do not silently lower precision or reduce minimum support.
Reference B0 uses fixed WSD014 positive-only threshold **0.05** with no
empirical selected-precision gate. Also report abstain-all B00.

Apply the frozen cutoff/abstention to 200-case DEV audit once.
Report: TP, FP, selected, abstained, selected precision, observed false
discovery fraction, coverage among all positive-gold cases, fraction of
all 200 audit cases with a positive selection, and full confusion-like
counts (including negative labels explicitly *abstained*, not predicted
different). Compare identical audit row IDs with B0. Retain all negative
and false-positive cases and both partition/source fingerprints.

**Success criterion for an exploratory component:** at least 10
audit positive predictions AND audit precision >= baseline precision
+ 10 percentage points, without any test data. Else classify as negative
or inconclusive. Such a result must NOT authorize synonym rewriting.

## Engineering / privacy requirements

An optional task-neutral, standard-library positive-only calibration API
must expose an immutable entire candidate curve and caller-controlled
calibration provenance; it must reject `test`, `audit`, malformed
scores/labels, empty classes, duplicate or invalid grid and malicious
type/NaN/Unicode inputs. The source-pinned evaluator alone can attest
original archive identities; generic caller scope strings are assertions.
No global caches or silent source rescans.

Record complete calibration and audit per-case **IDs, Boolean gold,
numeric DEV score, B0 and gated decisions** without source Swedish
sentences, private texts or pretrained model data. One short offline
source-free hosted run (no GPU/network). All original SHA identities,
test results, failed controls and negative outcomes must be archived.
Remove temporary CI. No automatic change to production source WSD or
approved synonym/compound/metaphor interpretation behavior.
