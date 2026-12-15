# CHARREF002 — TRAIN-exclusive character evidence gate (frozen protocol)

Date: 2026-12-15. Based on public `tokenizer-engine` main `3e153f18dc7193bc49eeedbe27b9e1766e478842`.
This protocol is committed **before implementing or scoring this candidate**.
No user/private files, real SCB labels, supplier originals or external corpus
are admitted.

## Hypothesis

CHARREF001, the authored fixed within-word char 3–5-gram IDF cosine
reference, labels all 10/10 answerable cases in each domain but wrongly
labels both underspecified controls; total exact accuracy remains 10/12.
A source-visible label may receive a spurious cosine edge from generic
boilerplate. Without fitting on the already-visible validation gold, ask:

> Does requiring one character n-gram associated with exactly one TRAIN
> label prevent some false matches while preserving unseen compounds?

The training-only specificity gate is an **abstention feature**, not a
trained classifier or proof of lexical meaning. Do not select among threshold
variants based on the 24 previously visible validation cases.

## One fixed candidate

1. Reuse the unchanged CHARREF001 `_fitted` TRAIN-only char 3/4/5-gram
   IDF weights, norms, cosine scores, case policies, zero/tie abstention
   and max-example-per-class ranking. No refit or new text normalization.
2. Build the gram -> distinct-label membership **only from the already
   prepared TRAIN exemplars**. A gram appearing in exactly one distinct
   training class becomes an eligible exclusive signal for that class.
   Multiple occurrences within the same class are allowed. There is NO
   minimum number of independent groups, to protect real rare terms.
3. For an otherwise selected top class, retain it only when the original
   query's char grams intersect that class's TRAIN-exclusive gram set
   by at least **one gram**. Otherwise **abstain**. One is fixed here;
   do not tune a different threshold from validation.
4. Unknown query grams do not count as TRAIN evidence. A boundary-shared
   generic gram present in several classes is not exclusive. Keep original
   technical case for spare parts (e.g. 10mF vs 10MF).

Only the frozen first-party 16 TRAIN / 24 VALIDATION rows from
`benchmarks/domain_commonness` are used, with source identity SHA-256:
TRAIN `03cf3d1d0b69ef30989b92a1b83e29b05eab242a1e60977075608a67d2a8bc7f`,
VALIDATION `14ce87ac85e7a4d63dac86b9e28e08c6653558d67dc57e046518a1471b269e1a`.
The original CHARREF001 benchmark files remain unchanged.

## Predeclared metrics and negative controls

For each domain report same-denominator (n=12) old char baseline vs gated
candidate: exact correctness including the 2 abstentions, clear Top-1,
clear coverage, class-macro Top-1, correct abstention, wrong forced-label
count, paired wins/losses/ties on **all 12** and failure counts grouped
by the frozen phenomenon field. No case IDs/text/grams in published metrics.

Tests: fixed source hashes; input permutation invariance; no VALIDATION
gold used in training; same-class duplicate gram cannot become a
different class; missing source grams cannot count; protected unit case;
train source scans once per fit; empty/unknown query abstention; copying
private vocabulary via debug repr prohibited; no selection on TEST. Any
new false positives or lost correct rare-class examples must be preserved.

## Interpretation

This is a retrospective, author-visible *small synthetic* challenge; a
positive result is only evidence that the specified gate behaves as intended
on these first-party cases. No posthoc tuning and **no claim of real Swedish
SNI/spare-parts improvement**. The private SNI char/hybrid and parts
technical+SI models must still be compared on frozen rights-reviewed,
source-disjoint original VALIDATION and an untouched later TEST.
