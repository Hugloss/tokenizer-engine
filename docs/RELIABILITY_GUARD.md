# WSD004 — conflict-aware reliability veto (opt-in)

WSD004 addresses one important limitation in WSD002: softmax confidence may
remain high when the provider families disagree or change their reliability.
It **does not** solve Swedish word-sense disambiguation, provide calibrated
probabilities, or infer trustworthy family independence from provider names.

The existing WSD001 heuristic, WSD002 learned selector and WSD003 reviewed
lexicon are unchanged. WSD004 runs *after* WSD002 and can only veto an
already-selected meaning. The original source sentence is never rewritten by
this module.

## How to compose the APIs

```python
from tokenizer_engine.learned_gate import FamilyModel, GatePolicy
from tokenizer_engine.reliability_guard import (
    ReliabilityPolicy, prepare_family_evidence, route_guarded,
)
from tokenizer_engine.sense_fusion import SenseCandidate
from tokenizer_engine.sense_router import (
    ContextDocument, EvidenceSignal, ExpansionTemplate, render_approved,
)

document = ContextDocument.from_text("Jag bilade upp golvet.")
mention, = document.mentions("bilade")
candidates = (
    SenseCandidate("travel", "körde bil"),
    SenseCandidate("demolition", "mejslade"),
)
# Hand-authored weights and evidence for API demonstration ONLY.
model = FamilyModel(
    ("travel", "demolition"), ("syntax", "lexicon"),
    (4.0, 3.0), (0.0, 0.0), "toy-manual", 0,
)
signals = (
    EvidenceSignal("demolition", "parser", "syntax", 2.2),
    EvidenceSignal("demolition", "dictionary", "lexicon", 2.0),
)
result = route_guarded(
    document, mention, candidates, signals, model, GatePolicy(0.7),
    ReliabilityPolicy(),
)
assert result.audit.accepted
assert result.baseline.learned.choice == "demolition"
assert result.chosen_sense == "demolition"
output = render_approved(
    document, (result.routed,),
    (ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),),
)
assert output.original == document.text
assert output.derived == "Jag mejslade upp golvet."
```

Even an accepted sense is **not** permission to change surface text unless a
reviewed exact-form grammatical template passes WSD001's independent guards.

## Derived evidence can be reused by other callers

`prepare_family_evidence(model, signals)` consumes the source signal
iterable once and exposes an immutable, separately inspectable snapshot:

- `by_family`: maximum raw strength per family and sense, capped at WSD002's
  raw value of 3; entries follow the original declared `model.senses` order.
- `family_weights`: learned coefficients, retained separately from provider
  strengths (negative weights are *not* statistical trust assessments).
- `providers_by_family`, `unknown_families`, `signal_count`: provenance
  and coverage; duplicate providers cannot create independent family votes.
- `signal_sha256`, `training_sha256`: source declaration and model training
  identifiers, not a publisher-data license/corpus digest.
- `strength(family, sense_id)`: public lookup of already-derived values.

Call `guard_selection(original_selection, snapshot, policy)` repeatedly with
different policies **without rereading provider source**. This may help inspect
threshold tradeoffs, but policies must be chosen without looking at test data.
`GuardedRoute.audit.votes` lists each family, learned coefficient, strongest
sense, runner-up strength and explicit disposition; accepted/rejected cases
also list support, opposition, conflict, ignored and unknown families.

`guard_gated_route(existing_gated_route, model, policy)` consumes the
original `GatedRoute.heuristic.raw_signals` tuple already retained by WSD002.
It verifies the training identity and contextual selection before producing a
separate, source-hash-bound `RoutedDecision`. Rejections clear the chosen
sense and paraphrase while preserving original model predictions and signals.

## Conservative fixed default

WSD004 requires >=2 positive-weight supporting families, no opposing
positive-weight families, family strength >=1.0, winner margin >=0.25, and
abstains for unknown families and within-family conflicts. A family with a
nonpositive learned coefficient is excluded as independent supporting
evidence by default. These are authored *policy values*, not learned
confidence bounds.

A large correlated or jointly shifted group can still agree on a wrong
answer. A veto can also reduce coverage dramatically. Treat all errors and
abstentions from the frozen [WSD004 experiment](../experiments/reliability_guard/PROTOCOL_WSD004.md)
as diagnostic data, not a deployed language model. No real Swedish corpus or
third-party lexical data is shipped.

## Completed frozen evaluation

The [WSD004 results](../experiments/reliability_guard/RESULTS_WSD004.md)
and [complete per-case receipt](../experiments/reliability_guard/receipt_WSD004.json)
retain all 300 ordinary/shifted pseudo-evidence cases and an independent
tamper-detecting auditor.

**Important negative result:** ordinary-test selected error **worsened from
18.1% to 19.2%** and coverage fell from 55.3% to 17.3%.
The constructed shifted-test selected error improved from 54.5% to 13.0%,
but coverage fell from 44.0% to 15.3%; the guarded shift's 95% Wilson
upper error bound is approximately **32.1%**, not a 15% guarantee.
No statistically valid Swedish-language safety claim follows.
