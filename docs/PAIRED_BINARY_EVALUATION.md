# Public reusable paired binary-evaluation snapshots (WSD007)

This standard-library-only API is **task-neutral**, requires **explicit original case/gold identity**, and never opens a source file, trains a model or creates a process-global cache. Use it when multiple independently evaluated binary policies need to share the same already-derived case metadata and perform reproducible *same-case* comparisons.

## One source pass, inspectable public evidence

```python
from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    BinaryEvaluationSnapshot, BinaryPairedComparison,
    prepare_binary_evaluation, compare_binary_evaluations,
)

# Original caller-supplied evidence. Neither source text nor a prediction
# model is embedded in the library.
first = [
    PairOutcome("test:1", True, True),
    PairOutcome("test:2", False, False),
    PairOutcome("test:3", True, None),  # first model abstains
]
second = [
    PairOutcome("test:3", True, True),  # order need not match
    PairOutcome("test:1", True, False),
    PairOutcome("test:2", False, False),
]

scope = "source-edition-and-clean-cohort-sha256-pinned-by-caller"
left = prepare_binary_evaluation(first, scope)
right = prepare_binary_evaluation(second, scope)
assert isinstance(left, BinaryEvaluationSnapshot)
assert left.by_case_id["test:1"].gold_same
assert left.case_ids == ("test:1", "test:2", "test:3")
assert left.gold_sha256 == right.gold_sha256

paired = compare_binary_evaluations(left, right)
assert isinstance(paired, BinaryPairedComparison)
assert paired.total == 3  # abstaining original case is retained
assert paired.both_selected == 2
assert paired.second_only_selected == 1
assert paired.first_only_correct == 1
assert paired.first_correct_total == 2
assert paired.second_correct_total == 2
assert paired.exact_two_sided_p_float == 1.0
```

All inputs use `PairOutcome(case_id, gold_same, predicted_same)` from the existing public `tokenizer_engine.context_pair` API. A binary prediction must be a **plain Boolean** or an explicit `None` abstention; integers 0/1 are not accepted as proxy predictions. A model that abstains on every case retains a full source denominator and an **undefined/uninformative** winner; an exact p-value of 1 in an all-zero-discordance comparison is **not proof** of high model quality.

`prepare_binary_evaluation()` consumes each caller input iterable exactly once, validates nonempty UTF-8 source scope, case-ID uniqueness, exact binary gold/decision types and hard row/ID-byte limits, then returns public immutable observations, source-order IDs and a read-only `by_case_id` map. Gold and decision SHA-256 values are source-derived fingerprints for independent provenance checks. They do **not** attest publisher rights or verify a model's training procedure; retain the corresponding original receipts.

`compare_binary_evaluations()` requires matching scope, case-ID set and gold labels. It reuses already prepared maps; it does not call original data providers again. The result exposes mutually exclusive joint-correct, joint-wrong, first-only-correct, second-only-correct and explicitly selected/abstained counts, a complete source denominator, per-model correct totals and an exact rational (`fractions.Fraction`) two-sided discordant-case binomial p-value. `exact_two_sided_p_float` is a convenience approximation, not the canonical evidence. A resource budget guards excessively large exact binomial tails.

## Source and semantic limitations

The frozen real-Swedish [WSD007 same-case study](../experiments/swewic_paired_comparison/RESULTS_WSD007.md) compared **two already known and independently fitted WSD006 models** on identical 999 SweWiC 2.0 clean test cases. The train-IDF cosine corrected **183** cases the nine-feature logistic missed, but lost **179** cases it got right: exact two-sided `p≈0.87474`. Both models got **278** cases wrong. This comparison is **exploratory post hoc**, not a new held-out cross-model superiority test, and it establishes no per-occurrence lexical sense IDs, Swedish synonym correctness, compound tokenization or generative language-model quality.

No wall-time reduction is established for this public snapshot API: it is **explicit source-derived reuse**, with source preparation and index construction costs. Do **not** insert the API into a latency leaderboard without a separate cold/warm paired experiment, hardware/source qualification and preserved regressions.

Primary evidence: [frozen protocol](../experiments/swewic_paired_comparison/PROTOCOL_WSD007.md), [original numerical receipt](../experiments/swewic_paired_comparison/receipt_WSD007.json), [independent auditor](../experiments/swewic_paired_comparison/audit.py), and [API tests](../tests/test_paired_binary_eval.py). Original SweWiC 2.0 sources: Gerlof Bouma/Språkbanken, DOI 10.23695/cxtk-xe95; original train/dev/test license CC BY-SA 4.0. No original publisher text or new trained model weights are distributed.
