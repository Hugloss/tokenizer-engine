# SEM002 — Does a Swedish meaning prediction survive option reversal?

**Primary metric: paired, exact meaning correctness, not position selection.**

The original SEM001 public benchmark contains 36 first-party Swedish
meaning-choice cases: 12 each for compounds, literal/figurative readings
and sense-specific paraphrases. Every category balances 5 A, 5 B and
2 genuine underspecification/abstention cases. This authored public set is
**not** an independently labeled, source-disjoint real-Swedish test.

SEM002 derives **two model-facing versions of the same original cases**.
Only the text of candidate A and candidate B is exchanged. The original
Swedish sentence, focus occurrence, codepoint/UTF-8 offsets and case IDs
are unchanged. Gold answers, rationale, groups and phenomenon names are
never exported in model-facing JSONL.

## Local, public-only workflow

```bash
PYTHONPATH=src:. python -m benchmarks.semantic_counterbalance.benchmark \
  inputs --order original > /tmp/sem002-original-inputs.jsonl

PYTHONPATH=src:. python -m benchmarks.semantic_counterbalance.benchmark \
  inputs --order swapped > /tmp/sem002-swapped-inputs.jsonl
```

Ask the **same, previously chosen external predictor** to process both
complete JSONL files separately, with fixed prompt, temperature, sampling,
model revision and response budget. Its inputs use the exact fields
`id`, `text`, `focus`, `occurrence`, `candidate_a`,
`candidate_b`; the model must output only one choice per ID.
Do **not** show the model SEM001's `gold_choice` or `rationale`.

Each resulting prediction JSONL file must have exactly the full 36
original IDs, one per line:

```json
{"id":"cmp-01","predicted_choice":"a"}
```

The field accepts `"a"`, `"b"`, or `null` (abstention). The
paired scorer will reject any missing, duplicated, unknown or invalid
prediction; it will never improve a denominator by dropping missing calls.

```bash
PYTHONPATH=src:. python -m benchmarks.semantic_counterbalance.benchmark score \
  --original-predictions /tmp/sem002-original-predictions.jsonl \
  --swapped-predictions /tmp/sem002-swapped-predictions.jsonl
```

A label `a` in the swapped input refers to **the original meaning B**.
SEM002 maps it back to B before computing accuracy, consistency or any
contrast group. Original and reversed prompt/source SHA256 values are
returned in the scorecard; the old SEM001 dataset remains source-pinned
to SHA256
`51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689`.

## What to report

Primary result: **both-versions-correct / 36**, with all six mandatory
abstentions included, plus 12-case per-phenomenon scores. The full
report additionally separates exact semantic consistency, both-selected
answerable coverage, one-sided abstention, wrong/conflicting selected
meanings, unsafe guesses on underspecified examples, original/swapped
independent accuracies and fully correct contrast groups.

Model order-invariance and model accuracy are different quantities.
Always `a` receives **15/36** accuracy in *each* presentation but
**0/36** semantic consistency and jointly correct. Always abstaining
can receive **36/36** consistency while only **6/36** jointly correct
and zero answerable coverage. A consistent choice of original meaning A
in both presentations is also **36/36** consistent, but only
**15/36** jointly correct. These are frozen arithmetic controls,
**not actual model predictions**.

```bash
PYTHONPATH=src:. python -m benchmarks.semantic_counterbalance.benchmark baselines
```

## Source, privacy and scientific limits

- There is **no** `--cases` or private dataset intake, external HTTP,
  model training or inference functionality in this benchmark.
- It accepts only the 36 exact, unchanged **public** SEM001 rows and
  only full prediction files supplied by the caller. It never writes
  predictions, changes gold labels, reads a private knowledge bank or
  uploads text to GitHub CI.
- The user must run the predictor independently; a successful scoring
  unit test or copied-gold oracle is **NOT** a trained model quality
  estimate. The original SEM001 labels are public, so prompt tuning or
  training on them invalidates any held-out accuracy interpretation.
- Order invariance on a 36-case nonblind authored dataset is a useful
  robustness test, not statistically independent Swedish understanding.
  Evaluate fresh, rights-cleared and independently annotated
  source/lemma-disjoint compounds, metaphor/literal readings and synonym
  ambiguity before a general accuracy claim.

[Preregistered SEM002 protocol](../benchmarks/semantic_counterbalance/PROTOCOL_SEM002.md)
records the hypotheses and required negative results.

## Exact source qualification

[Original two-seed control run #49471198173](https://github.com/Hugloss/tokenizer-engine/actions/runs/49471198173)
reported unchanged-source, deterministic option-swap and mandatory
negative-control values. [Final original-receipt audit
#49471577395](https://github.com/Hugloss/tokenizer-engine/actions/runs/49471577395)
passed **14/14 independent receipt/source/corruption tests** and
**464/464 standard-library package tests**, with no new model prediction
data or private source. The first archival attempt failed on an auditor
test import typo and is recorded in
[SEM002 original results](../benchmarks/semantic_counterbalance/RESULTS_SEM002.md).

The original seed-0 and seed-123 complete receipts, independent
auditor and verification manifest are stored under
[benchmarks/semantic_counterbalance](../benchmarks/semantic_counterbalance/).
**No actual LLM evaluation has been run yet**; the next evidence input
must be the same externally frozen predictor applied to both
complete JSONL prompt sets.
