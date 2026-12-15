# WSD015 — Development-only recall guard and Swedish WiC risk tradeoff

## Why another accuracy test?

WSD014's unchanged train-IDF character-context similarity reached **569/999**
(56.96%) on the exact-pair-clean original SweWiC test, but correctly
identified only **109/500** same-sense usages. High overall accuracy obscured
low positive-class recall. Blindly lowering its threshold can raise false
claims of semantic equivalence, especially unsafe when downstream consumers
use positive matches to authorize synonyms.

The new task-neutral stdlib **tokenizer_engine.recall_guard** reports the
entire numeric development threshold sweep and permits a candidate only when
all caller-declared DEV quality constraints pass. It retains source/observation
SHA-256, cutoff choice, confusion matrices and rejection reason. This is
explicit, reusable decision-policy evidence, not a trained Swedish model
or a population error guarantee.

## Minimal API

~~~python
from tokenizer_engine.recall_guard import choose_guarded_recall

# Development-only sample labels; never fit policy on TEST.
dev_scores_and_labels = (
    (0.09, True), (0.07, True), (0.06, True), (0.03, True), (0.02, True),
    (0.01, False), (0.02, False), (0.025, False),
    (0.035, False), (0.04, False),
)
report = choose_guarded_recall(
    dev_scores_and_labels,
    scope="dev",
    source_sha256="a" * 64,  # example only; real callers pin actual DEV member
    thresholds=(.02, .025, .03, .04, .05),
    baseline_cutoff=.05,
    min_negative_correct=3,
    max_correct_loss=1,
    min_true_positive_gain=1,
)
assert report.admitted
assert report.cutoff == .03
assert len(report.sweep) == 5
assert report.selected.tp == 4
assert report.selected.tn == 3
~~~

There are no built-in source readers, model downloads, hidden caches,
test-set labels or pretrained sense inventories. The scope="dev" flag and
SHA-256 are caller attestations: the library cannot prevent a deliberate
misrepresentation of a test cohort as development. The WSD015 evaluator
independently checks the publisher DEV source and historical WSD014 model.

## Original SweWiC result

[WSD015 protocol](../experiments/swewic_recall_guard/PROTOCOL_WSD015.md)
predeclared 21 cutoffs at 0.005 spacing between 0.000 and 0.100,
minimum 200/250 DEV negative-class correct, maximum 10/500 DEV aggregate
accuracy loss, and at least +10/250 DEV same-sense true positives.
The frozen DEV chose **0.03** instead of **0.05**:

| Same fixed 999-case clean TEST | B0 0.05 | DEV-admitted 0.03 |
| --- | ---: | ---: |
| Correct | **569** | 565 |
| TP (same sense) | 109 | **167** |
| FP (different meanings falsely matched) | **39** | 101 |
| Same-sense recall | 21.8% | **33.4%** |
| Different-sense specificity | **92.18%** | 79.76% |
| Correctly predicted "same" precision | **73.65%** | 62.31% |

Exact paired McNemar p = 0.7843 for the -4 total correctness
difference. Test negative-class specificity of 79.76% falls below
the DEV gate's intended 80%. This is a **mixed, nonpromoted result**.
Do not select 0.03 by default on its recall gain alone.

[Original results](../experiments/swewic_recall_guard/RESULTS_WSD015.md),
[full numeric receipt](../experiments/swewic_recall_guard/receipt_WSD015.json),
[all 1,500 original decisions](../experiments/swewic_recall_guard/receipt_WSD015_cases.json),
[no-network auditor](../experiments/swewic_recall_guard/audit.py)
and [regression tests](../tests/test_recall_guard.py)
preserve both improvements and failures.

**Restriction:** SweWiC test was already viewed in earlier studies;
repeated evaluation is exploratory, not independent. Binary WiC usage
does not establish compound semantics, figurative interpretation or
safe grammatical synonym substitutions. Real prospective held-out,
source/lemma-disjoint testing with reviewed sense labels and calibrated
selective decision risks is still required.
