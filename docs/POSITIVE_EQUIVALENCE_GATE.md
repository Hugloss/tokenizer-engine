# WSD017 — Positive-only equivalence evidence, not automatic synonyms

**Goal:** Avoid unsafe assertions that two word usages are synonymous when
the only evidence is an imperfect contextual similarity score.

The optional, task-neutral standard-library module
`tokenizer_engine.positive_only_gate` can turn an uncalibrated
numeric same-sense similarity score into **True** (positive candidate)
or **None** (abstention). It **never emits False** as if weak similarity
established a different sense, and it never rewrites original text.

The `choose_positive_only_cutoff` API retains an immutable complete
calibration candidate curve, source/observation SHA-256, empirical
false-discovery/coverage counts and an explicit selected-or-abstain
reason. The caller must attest that its source really is an independent
calibration cohort. The helper does not independently authenticate
training/test provenance or prove source-family independence.

## Minimal first-party numeric illustration

~~~python
from tokenizer_engine.positive_only_gate import (
    choose_positive_only_cutoff, positive_only_decision,
)
rows = (
    (.20, True), (.18, True), (.15, True), (.11, True), (.06, True),
    (.13, False), (.10, False), (.08, False), (.04, False), (.03, False),
)
report = choose_positive_only_cutoff(
    rows,
    scope="calibration",
    source_sha256="b" * 64,  # example only; real callers pin actual source
    cutoffs=(.05, .09, .11, .14, .18),
    min_selected=2,
    max_false_discovery_fraction=0.0,
    min_positive_support=2,
)
assert report.cutoff == .14
assert positive_only_decision(.16, report.cutoff) is True
assert positive_only_decision(.13, report.cutoff) is None
~~~

Returning True only says "this is a threshold-selected candidate":
it **does not** establish a reviewed synonym. For production paraphrase
or phrase rewriting, additional source-verified WSD003 direct senses,
WSD011 explicit equivalence links, accurate inflected surface forms
and separately validated context are mandatory.

## Original numeric Swedish WSD017 study

WSD017 freezes an **ID-only 300 calibration / 200 DEV audit**
partition of the original WSD015 500 **development** numeric scores.
It does not load source sentences, TEST source labels or the original
publisher archive. The already-viewed DEV labels make the audit
exploratory, not prospective unseen performance.

Calibration admitted cutoff **0.15** (vs previous **0.05**) at
**87.5% selected precision (14/16)**. But the separate audit precision
was **76.92% under both cutoffs**, while selected support shrank
26→13, positive recall 19.8%→9.9%, and incorrect selected positive
claims 6→3. The predeclared +10 percentage-point audit precision
gain criterion failed: there is **no qualified semantic precision gain**.

| 200-case DEV audit | 0.05 | 0.15 |
| --- | ---: | ---: |
| Correct positive decisions | **20** | 10 |
| Incorrect equivalence decisions | 6 | 3 |
| Selected precision | 76.92% | 76.92% |
| Same-gold recall | 19.80% | 9.90% |
| Abstained | 174 | 187 |

[Preregistered original protocol](../experiments/positive_equivalence_gate/PROTOCOL_WSD017.md),
[full negative results](../experiments/positive_equivalence_gate/RESULTS_WSD017.md),
[all source-free decisions](../experiments/positive_equivalence_gate/receipt_WSD017_cases.json)
and [auditor](../experiments/positive_equivalence_gate/audit.py)
retain that limitation. Source rights and independent semantic
review remain open for genuine Swedish compound, metaphor and
synonym accuracy evaluation. This API remains opt-in and does not
change any tokenizer or WSD model default.
