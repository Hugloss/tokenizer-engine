# Reusing an immutable binary gold/ID cohort across multiple models (EXP029)

**Use this opt-in standard-library API only when multiple model prediction streams share the same exact, caller-validated source IDs and gold labels.** It does not open corpus files, train models, infer Swedish word senses or cache anything globally.

## Exact source and model preparation

```python
from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    prepare_binary_evaluation, compare_binary_evaluations,
)
from tokenizer_engine.binary_gold_reuse import (
    CompiledBinaryGoldCohort, compile_binary_gold_cohort,
    prepare_predictions_for_cohort,
)

scope = "caller-owned-source-edition-and-clean-cohort-v1"
gold = [
    PairOutcome("case:1", True, None),
    PairOutcome("case:2", False, None),
    PairOutcome("case:3", True, None),
]

# The original source is validated once by the existing WSD007 API.
original = prepare_binary_evaluation(gold, scope)

# Compile the original IDs/gold/source hash and retain them explicitly.
compiled = compile_binary_gold_cohort(original)
assert isinstance(compiled, CompiledBinaryGoldCohort)
assert compiled.case_ids == ("case:1", "case:2", "case:3")
assert compiled.index_by_case_id["case:2"] == 1
assert compiled.gold_sha256 == original.gold_sha256

# Each independent predictor supplies exactly one Boolean/None per source ID
# IN ORIGINAL SOURCE ORDER. No original gold or source-ID scan is repeated.
a = prepare_predictions_for_cohort(compiled, (True, False, None))
b = prepare_predictions_for_cohort(compiled, (True, True, True))

# Consumers get the exact same public WSD007 result type, including original
# source-order cases, by-ID evidence, gold SHA and decision SHA.
reference = prepare_binary_evaluation((
    PairOutcome("case:1", True, True),
    PairOutcome("case:2", False, False),
    PairOutcome("case:3", True, None),
), scope)
assert a == reference
assert a.decision_sha256 == reference.decision_sha256
assert compare_binary_evaluations(a, b) == compare_binary_evaluations(reference, b)
```

The `CompiledBinaryGoldCohort` explicitly exposes `scope`, original-order `case_ids`, `gold` labels, `sorted_case_ids`, read-only `index_by_case_id` and original source SHA. The initial compiler checks source-map consistency and its gold SHA **once**. Subsequent `prepare_predictions_for_cohort` calls reuse these derived structures, consume each model prediction iterable **exactly once**, and hash only the new model's decision stream in the original canonical ordering. Missing/extra predictions, fake numeric Booleans, invalid source sizes and budget violations cause errors; there is no silent truncation.

This is NOT a source-rights attestation. The original source was validated by the existing WSD007 `prepare_binary_evaluation` public factory and must remain unchanged during all model predictions. If original cases, scope, gold labels or source edition change, prepare a **new** cohort. Callers must provide their own original source/acquisition rights and reproducibility receipts.

## Paired performance — including negative cold results

A frozen two-core Python 3.13 synthetic workload with 999 authored cases and four complete 9-pair timing arms measured the following **cold speedups including original source preparation plus compilation**:

| Same source / model count | Old preparation / model | Compiled source preparation, cold | Cold ratio |
| --- | ---: | ---: | ---: |
| 1 model | 1.085 ms | 2.082 ms | **0.521× regression** |
| 4 models | 4.299 ms | 3.869 ms | **1.111×** |
| 8 models | 8.767 ms | 6.320 ms | **1.387×** |
| 16 models | 17.167 ms | 11.078 ms | **1.550×** |

Warm reuse without source compilation was ~**1.83–1.86×**, but **must not be claimed for the first use**. The first source preparation and index construction cost were observed as separate single samples; timing regressions and complete extra runs remain archived.

**Admission rule:** keep `prepare_binary_evaluation` for one model. For at least four predictors sharing a cohort, compile explicitly only when workload profiling justifies it; the four-model gain was modest and is not guaranteed on other hardware. The compiled method is **not the default** and has no relevance to tokenizer accuracy, generative language-model quality, Swedish word sense prediction, or vLLM throughput.

Evidence: [pre-implementation protocol](../experiments/binary_gold_reuse/PROTOCOL_029.md), [complete results including 1-model loss](../experiments/binary_gold_reuse/RESULTS_029.md), [all four original raw-run receipt hashes](../experiments/binary_gold_reuse/RECEIPTS_029.json), [independent source/score/timing auditor](../experiments/binary_gold_reuse/audit.py), [corruption/replay controls](../experiments/binary_gold_reuse/test_replays.py), and the [component benchmark ledger](COMPONENT_BENCHMARKS.md).
