# CHAREVID001 — Prepared task-neutral character evidence verification

**Frozen preimplementation plan:** [CHAREVID001_PREPARED_CHARACTER_EVIDENCE.md](CHAREVID001_PREPARED_CHARACTER_EVIDENCE.md)
committed at `916999892f0268ae7976d7011ffa56176478cb3d`.
**Source base:** public tokenizer main `0afc2f82e317fcb4954155088097efb2ce4fefa3`.
**Date:** December 15, 2026.

## New API without labels or taxonomies

`src/tokenizer_engine/char_evidence.py` provides three standard-library
primitives independent of any SNI code, spare-parts family, publisher or model:

```python
from tokenizer_engine.char_evidence import compile_char_evidence

# Texts must be from an externally rights-reviewed, already split TRAIN.
prepared = compile_char_evidence(train_texts, fold_case=False)
query = prepared.prepare("axialkullager")
scores = prepared.cosines(query)       # one score per original TRAIN text
shared = prepared.shared_grams(query, 0)  # SENSITIVE if source is private
```

All derived vocabulary, binary per-document gram sets, norms and
smoothed squared IDF are fitted once from TRAIN text. `prepare`
extracts query grams once, and the same prepared query may be reused
against any number of already compiled originals without rescanning
the source. Exact originating-profile identity is checked before
scoring to prevent applying an unrelated corpus's TF/IDF to a query.

Optional `train_grams(i)` and `shared_grams(query,i)` expose **sensitive
in-memory lexical evidence explicitly** for downstream reviewers; do
not emit these fields in public receipts. Default repr hides gram
vocabulary, and pickle export of both the model and prepared query
raises a controlled TypeError. This does not make a hostile process
secure; callers must retain independent privacy/access controls.

No class labels, group statistics, class-specificity gate, classifier
threshold, SNI official hierarchy, source rights review or product
compatibility logic is included. Those stay in private
`classification-engine`. This is a new API: the original
CHARREF001/002 experiment files and negative outcomes are unchanged.

## Score-parity and local verification

On the exact original first-party-authored public CHARREF001 source
(8 TRAIN and 12 validation per SNI-inspired and spare-parts-inspired
domain), the new reusable corpus compiler produced **exactly equal**
binary within-word grams, TRAIN smoothed IDF squared norms and cosine
scores for **192/192 individual exemplar/query comparisons**.
There was no evidence of a numeric score change or new classifier win.

Locally executed in Python 3.13, `PYTHONPATH=src:.`:

| Test group | Per seed | Seeds | Result |
| --- | ---: | --- | --- |
| New compiled character evidence | 9 | 0, 1, 43 | 27/27 PASS |
| Frozen CHARREF001 reference | 11 | 0, 1, 43 | 33/33 PASS |
| Frozen CHARREF002 gate | 14 | 0, 1, 43 | 42/42 PASS |
| **Combined** | **34** | **3** | **102/102 PASS** |

Exact local `git hash-object` matches the connected GitHub blobs:
`src/tokenizer_engine/char_evidence.py`
`b3bc3ed48af629f16dac59621d9e35efae0132ba`,
`tests/test_char_evidence.py`
`4b99a7f2d4ae21963cba5b7f9acddffe3b1754ae`.

**Verification limitation:** local files reconstructed the exact new
public module, tests and original CHARREF001/002 experiment files,
but used a minimal equivalent `sense_fusion.word_spans` test
implementation, not a fully checked-out native tokenizer repository.
Full clean-checkout suites, native private SNI/spare-parts integration,
and rights-approved original source training remain **UNEXECUTED**.

## Preserved negative finding and test correction

One initial focused test **FAILED** because it assumed that the
unrelated words `kullager` and `oljefilter` would have zero shared
character grams. Both end with `er`, yielding the legal within-word
trigram `er `. This is accidental string overlap, not demonstrated
semantic/fitment equivalence. The test assertion was corrected to
explicitly expect and document that shared gram; reruns passed.
No score formula, candidate threshold or lexical data was modified
to hide this negative finding.

**Decision:** reusable source/memory evidence API, not a new
classifier or an empirically validated accuracy improvement.
CHARREF002's previously published 12/12 authored score and its
posthoc false-positive `bolaget erbjuder` remain unchanged. Real
SNI/company or supplier-part prediction requires externally
approved, source-disjoint evaluation against the actual existing
char/hybrid and technical+SI models, including abstention.
