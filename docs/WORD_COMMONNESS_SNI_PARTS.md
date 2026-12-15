# TRAIN-only word commonness for domain retrieval (2026-12-14)

## Why

SNI business-activity descriptions frequently contain phrases like *bolaget
bedriver verksamhet med*. Spare-parts descriptions often include *reservdel
till maskin*. A pure word-overlap retrieval score may rank these boilerplate
matches above a specific but less frequent diagnostic term. Commonness is
**corpus- and domain-dependent**, not a universal Swedish stopword dictionary.

This change introduces a task-neutral word document-frequency profile; the
private classification-engine retains responsibility for SNI official codes,
parts family labels, rights clearance, train/group partitions, calibration and
production promotion. No official code labels, catalog records, publisher
corpora, or private knowledge-base sentences are in this public repository.

## Public API

```python
from tokenizer_engine.word_commonness import (
    fit_word_commonness, prepare_words, prepared_lexical_overlap,
)

# TRAIN ONLY: each document can be a verified independent group representative.
profile = fit_word_commonness(train_texts, fold_case=True)
common_forms = profile.common(minimum_share=0.75)  # PRIVATE if train_texts private
query = prepare_words("bolaget bedriver verksamhet med fasadmålning", profile)
candidate = prepare_words("fasadmålning", profile)
score = prepared_lexical_overlap(query, candidate, profile, weighting="idf")
```

Each original training string is scanned exactly once to fit document and term
frequencies. A prepared document retains its lexical set, not source text;
callers prepare frequently reused candidate strings once, then reuse the
immutable sets and precomputed IDF weights. The original, reversible UTF-8
byte codec and original text stay unchanged. `idf = log((N+1)/(df+1))` has
zero weight for terms appearing in all training documents; it **does not**
destructively drop words, stem compounds or expand uncertain synonyms.

For technical parts, callers should consider `fold_case=False`: `10mF` and
`10MF` must not silently collapse. Existing supplier-specific SI/dimensional
normalization in the private consumer remains authoritative for exact units,
manufacturer codes and physical compatibility. Literal word DF cannot replace
that logic. Fitting on duplicate supplier records changes the frequency
population; the downstream consumer must choose group representatives or
supplier-balanced training **before** calling this primitive.

## Authored public benchmark

`benchmarks/domain_commonness` holds 16 TRAIN rows and 24 VALIDATION rows,
written specifically for this benchmark and divided equally between fictional
Swedish SNI activity and spare-part-family examples. Group identifiers, text
and row identifiers are nonoverlapping across splits. The labels here are
fictional descriptive classes, **not official SNI codes or supplier family
records**. All rows and provisional meanings were authored, not exported from
protected sources or repurposed from the private knowledge bank.

The fixed competitor is unweighted overlap; the challenger is TRAIN-only
smoothed-IDF overlap. Both select the highest per-label matching training
example; a zero-score or exact top-score tie abstains. The evaluation is
only a miniature stress diagnostic, **not** the real SNI or parts prediction
pipeline. Predeclared measures: exact correctness including abstention,
clear-case Top-1 and coverage, class-macro Top-1, abstention-control accuracy,
and failure counts per phenomenon. Do not select hyperparameters against the
validation rows and subsequently report the score as independent accuracy.

Run without optional ML downloads:

```bash
python -m pip install -e .
python benchmarks/domain_commonness/benchmark.py
python -m unittest tests.test_word_commonness tests.test_domain_commonness_benchmark -v
```

### Measured on the authored fixture (Python 3.13, standard-library only)

| Domain | Train/valid | Uniform exact | Train-IDF exact | Clear Top-1, uniform → IDF |
| --- | ---: | ---: | ---: | ---: |
| Fictional SNI activities | 8 / 12 | 9/12 (75.0%) | 10/12 (83.3%) | 7/10 → 8/10 |
| Fictional spare parts | 8 / 12 | 9/12 (75.0%) | 10/12 (83.3%) | 7/10 → 8/10 |

**Preserved negative results:** both approaches miss one unseen compound
and one unseen synonym in *each* domain (4 failures altogether for IDF).
Commonness cannot infer that `vattenrörsinstallationer` relates to
`vattenledningar`, or that `packbox` refers to a specific seal in context.
No physical fitment is inferred. Neither the 8.3 percentage point illustrative
change nor the synthetic Top-1 is evidence of real-world SNI or supplier
accuracy improvement, calibrated confidence or rights approval.

### Promotion gate in classification-engine

Before any optional model is used for SNI or parts, freeze the **same**
rights-cleared TRAIN, source/group-disjoint VALIDATION and untouched TEST.
Fit profile vocabulary/DF only on TRAIN (with explicit source/supplier
balancing); apply the existing code/identifier feature-leakage scrubbers in
the private consumer first. Compare against its **actual** char/hybrid and
technical+SI baselines, not the weak overlap baseline here. Require improved
private held-out Top-1 and no regression in Top-k, class macro, supplier/group
robustness, coverage or abstention. Preserve all negative experiments and
select one final candidate before one later TEST. Do not print, commit or
publish private word lists, example text, MPNs, IDs, labels, score traces or
unaudited aggregates. Unclear compounds and synonyms must remain unresolved
or pass through separately reviewed context-sensitive evidence; never add a
global synonym map based on this frequency signal.

## CHARREF001 — A stronger character baseline changes the failure pattern

The fixed [CHARREF001 protocol](../experiments/char_ngram_reference/PROTOCOL_CHARREF001.md)
and [negative result/receipt](../experiments/char_ngram_reference/RESULTS_CHARREF001.md)
compare a standard-library within-word character 3–5-gram IDF cosine
reference with the historical literal word-IDF diagnostic on the **same
unchanged authored** TRAIN/VALIDATION files. Both achieve **10/12 exact**
in both fictional domains. The char baseline correctly labels all **10/10**
answerable cases per domain but **fails both 2/2 abstention controls**;
literal IDF labels 8/10 answerable and correctly abstains on 2/2 controls.
Do not treat the char gain on compounds/synonyms as proof of semantics or
improved real-world SNI/parts accuracy. No thresholds were tuned against
these already-known public validation cases. The original source and
WORD001 benchmark files remain byte-for-byte unchanged.

## CHARREF002 — Training-class-specific evidence gate (nonpromoted)

[CHARREF002 protocol](../experiments/char_ngram_specificity/PROTOCOL_CHARREF002.md)
was committed before implementing its fixed candidate. An opt-in,
experiment-only gate retains CHARREF001's selected label only if a
query n-gram is shared with TRAIN text from that label and with no
other TRAIN class. The same 24 public authored cases improve from
10/12 to **12/12 per domain** by rejecting the two generic
underspecified inputs without losing any of the ten answerable
examples. The original baseline is unchanged.

**Do not generalize from 12/12.** The evaluation corpus and its
answers were visible before model design; [posthoc adversarial cases](../experiments/char_ngram_specificity/RESULTS_CHARREF002.md)
show that a class-exclusive generic phrase such as `bolaget
erbjuder` still causes a false label and that some valid-looking
cosine choices are abstained when no exclusive grams are present.
The complete [aggregate receipt](../experiments/char_ngram_specificity/RECEIPT_CHARREF002.json)
contains gains and all denominators, not source sentences.
No validation threshold was fitted and no actual SNI or parts
classifier was changed. Do not import benchmark code as a new
production tokenizer; classification-specific gate policy belongs
in a private, source-reviewed consumer after true independent
validation against stronger existing baselines.

## CHAREVID001 — Prepared public character evidence, no classifier labels

The new general `tokenizer_engine.char_evidence.compile_char_evidence`
method exposes reusable, label-free TRAIN character grams, smoothed IDF
norms and cosine scores with one original source-document pass. It does
**not** embed the CHARREF002 class-specificity gate or SNI/parts domain
labels. A private consumer may decide how to compare its scores
against group-disjoint SNI and supplier-family reference classes
without duplicating source parsing and feature preparation.

[Public protocol](CHAREVID001_PREPARED_CHARACTER_EVIDENCE.md) and
[verification results](CHAREVID001_VERIFICATION.md) show exact
192/192 frozen CHARREF001 score parity plus the important negative
that unrelated part terms can share incidental character grams.
No rights-approved original-data classification improvement has been
measured, no deployment default changed, and source/label/privacy
policy remains in `classification-engine`.
