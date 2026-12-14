# EXP050 — Root-cooccurrence component evaluation, without gold-data access

`experiments/root_component_split/component_split.py` is an
**experimental, source-neutral** alternative to EXP008's strict-root
evaluation preflight. It is not a new production tokenizer or automatic
replacement of the historical EXP008 hash scheme.

## Public reusable source evidence

The caller supplies immutable **independently reviewed** EXP008-style
`ReviewedWord` and optional explicit `ReviewedAlias` records. The
function constructs connected root-family components, assigns whole
components to frozen 65/15/20 SHA256 buckets and exposes the **full**
`RootComponentEvidence` collection and an EXP008-compatible `SplitAudit`.
No source file, CSV loader, private corpus, tokenizer model or neural
training is invoked.

```python
from experiments.real_swedish.preflight import ReviewedWord
from experiments.root_component_split.component_split import (
    certify_connected_components,
)

reviewed = (
    ReviewedWord("source-1", "skogsväg",
                 ("skog", "väg"), (5,), "compound"),
    ReviewedWord("source-2", "skogsbil",
                 ("skog", "bil"), (5,), "compound"),
    ReviewedWord("source-3", "mattor",
                 ("matta",), (), "root"),
)
plan = certify_connected_components(reviewed, min_compounds=1,
                                    min_controls=1)

# Explicit source-evidence and limits; no implicit training:
print(plan.components)                # root IDs, source IDs, cohort
print(plan.audit.cohorts)             # original AuditedWord records
print(plan.audit.exclusions)          # discarded ambiguous inputs
print(plan.largest_component_fraction)
print(plan.giant_component_warning)   # true if >50% source group
print(plan.audit.strict_root_qualified)
```

**Important:** A three-record demonstration does not satisfy real-corpus
sample-size requirements. Check `strict_root_qualified` and exact
cohort supports before any downstream evaluation. EXP008's
`certify_training_teacher_ids()` and `certify_shared_text_exposure()`
operate on the returned `plan.audit` and remain strict train-only gates.

## What changes mathematically

The original EXP008 scheme hashes *each root separately*, excluding
compounds whose roots receive different cohorts. If a valid original
compound contains two distinct independently hashed roots, its
probability of surviving all three hash cohorts is
`0.65² + 0.15² + 0.20² = 0.485`.

EXP050 first groups all eligible source roots connected by any original
unambiguous reviewed word into an **indivisible graph component**. It
then hashes the component's lexicographically least canonical root with
a new **frozen** salt. This preserves the strict no-overlap condition,
and every eligible word has all its roots in the same cohort.

The tradeoff is that a large connected root graph may force most words
into **one** cohort. EXP050 reports the largest group's share and fails
qualification if it exceeds 50% of eligible surfaces. Even absent a
giant group, train+validation compound supports and test compound/root
sample thresholds must pass. Never tune the salt or split after looking
at downstream model results to manufacture coverage.

All full-corpus root labels are seen during graph *partitioning*, so
this is a transductive group-split design, **not an inference-time
dictionary, unseen-meaning proof or train-only model input**. Source
rights, ambiguous annotations, and the final eligibility denominator
remain separate review responsibilities.

## Independent source gate

[EXP050 preregistered protocol](../experiments/root_component_split/PROTOCOL_050.md)
and original authored fixtures measure only deterministic evaluation
feasibility. The intended CoDeRooMor original CSVs remain pending
rights/schema/source-byte approval through
[data-index #446](https://github.com/Hugloss/data-index/issues/446)
and [data-acquisition #562](https://github.com/Hugloss/data-acquisition/issues/562).
No original publisher rows, private learning-bank records or model weights
are stored, transmitted to CI, or claimed as verified Swedish gold data.

This algorithm is not evidence that tokenizer segmentation is more
accurate, shorter, faster or better suited to language-model generation.
