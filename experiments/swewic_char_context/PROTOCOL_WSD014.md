# WSD014 — Train-only Swedish character-context WiC transfer study

**Preregistered on 2026-12-15 before model code / result inspection.**
Baseline main: `b3fd3d3bd4bb049e9d7839b87be55b902e41e9f3`.
Avoid changing concurrent #86 WSD013 cue-safety, #90 SEM002 counterbalance,
and #91 EXP054 spelling work.

## Research question / what is measured

Can a **fixed character 3–5-gram context similarity** improve *real* Swedish
word-in-context same-vs-different meaning prediction over the already-frozen
WSD006 train-IDF word-context cosine? Character morphology may bridge
inflected nearby terms where exact word-overlap fails, but may also introduce
spurious similarity. Both positive and negative outcomes must be retained.

This is **binary same/different usage**, NOT sense-ID selection, compound
segmentation, figurative interpretation or synonym substitution accuracy.
These broader properties need separate independently labeled evaluations.

## Source and evaluation qualification

- Original publisher: Gerlof Bouma / Språkbanken SweWiC 2.0 (2023),
  DOI 10.23695/cxtk-xe95; original train/dev/test license CC BY-SA 4.0.
- Input source ZIP SHA256
  `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`,
  original publisher train 4486, dev 500, test 1000 pairs. Reuse frozen WSD005
  exact SHA/schema/case audits, including known dev:4/test:455 duplicate.
- 999-case exact-pair-clean test is primary; 1000 original full and 997
  router-compatible exact-clean are secondary. No row drops without explicit
  denominators; preserve accuracy/confusion matrices. No train/dev lexical
  contamination of test set, although surface/lemma/source-domain overlap
  remains and original test labels have **already been observed in WSD006**.
  Hence any new result is a **post-existing-test exploratory replication**,
  NOT an independent unseen-test or prospective superiority finding.
- Only 4486 original TRAIN pairs may contribute IDF vocab, corpus counts
  and all other fit parameters. Only 500 DEV labels may select among
  prespecified candidates or thresholds. Test labels never select a model.

## Frozen candidates / training

Re-use unchanged WSD006 ContextFeatureCompiler:
- Each exact focus occurrence is excluded from up to six left + six right
  casefolded Unicode word tokens; source offsets retained.
- Baseline B0: word-IDF cosine, threshold selected on development from
  `0.00,0.05,...,1.00` using unchanged WSD006 tie rule.
  Require that this reproduces **273/500 development**, **543/1000 full**
  and **542/999 clean** published WSD006 baseline results before comparing.
- B1: train-only IDF-weighted character n-gram cosine over context tokens.
  Each casefolded context token is padded with `^` and `$`, then
  character substrings of lengths exactly 3, 4 and 5 are counted;
  original focus tokens are never used as grams. Count the per-occurrence
  term frequency; train document frequency over 2*4486 original focus
  occurrences. IDF = `log((1+N)/(1+df))+1`. OOV IDF uses df=0.
  Pure Python, deterministic token order.
- B2: fixed equal-weight blend of B0 cosine and B1 cosine,
  `0.5*word_cosine + 0.5*char_cosine`.
- For B1/B2, select thresholds only on the same fixed dev grid
  `0.00,0.05,...,1.00`. Select **one** challenger on DEV accuracy,
  with tie preferring B2 and then higher conservative threshold; do
  not retune mixing ratio, character lengths or weighting.
- A challenger is **eligible for promotion only if** its DEV correct
  total exceeds B0 by >= 5/500 (1 percentage point). Otherwise retain
  both candidate test metrics and select baseline for operational default.
  This is a fixed decision rule, not a significance test.

## Original outcome collection

- Run under 2 CPU affinity, Python 3.11 stdlib, original source acquired
  ephemerally with validated checksums, no model or corpus download other
  than pinned publisher ZIP. No publisher sentences, focus strings,
  external source metadata or trained weights committed.
- Report all 3 methods (B0/B1/B2) on full 1000, clean 999 and eligible 997,
  complete dev, threshold, confusion counts, false positives/negatives and
  exact *paired* comparison versus B0 using the existing immutable
  paired_binary_eval library. Report sample sizes and selection status.
- Store deterministic SHA-256s of train-only derived character vocabulary,
  dev/test predictions, source version and numeric receipt. No arbitrary
  snapshot/prompt tuning on this already-observed test.
- If source download fails, archive failure as an acquisition problem,
  not a negative accuracy measurement. If candidates regress, retain them
  as **negative quality evidence** and don't expose a new production API.

## Unit controls

Synthetic TRAIN/DEV ReadSplit: reject dev fitting, preserve exact focus and
source, exclude focus from grams, require symmetric pair scoring, ensure
train-only weights invariant after dev/test scoring, validate Unicode/
UTF-8/NUL and bounded input, gold-label permutation cannot change features,
no hidden global caches; verify scored zero-overlap and matching-context
extremes. Re-run existing WSD006 baseline tests before real evaluation.

## Stop / interpretation

One predeclared real-source experiment; no repeated model modifications after
the first test labels are observed. Threshold success on DEV is not a
statistical generalization claim; WSD007 prior 54% real Swedish results
and source-domain shift are limitations. Do not equate any higher binary WiC
score with better understanding of compounds, idioms or synonyms.
