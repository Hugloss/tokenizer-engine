# EXP028 — Adaptive compound ranking and public derived evidence

**This is an experimental, explicitly selected API.** The default
`CompoundTokenizer` and EXP027 `BoundedCompoundTokenizer` are unchanged.
Synthetic comparisons show a **5.632×** dense-component gain with a
**1.344×** unknown-word benefit in the amended run, but **~9% sparse and
Unicode regressions**. The predeclared mixed guard failed in all three
successful original timing runs; do not make this adapter automatic.

## One-shot explanation: original source is scanned once

```python
from tokenizer_engine.adaptive_compounds import AdaptiveCompoundTokenizer

tokenizer = AdaptiveCompoundTokenizer({"skog": 20, "väg": 15})
evidence = tokenizer.analyze_with_evidence("skogsväg", top_k=16)
print(evidence.strategy)          # "original" or "bounded"
print(evidence.source_edge_count) # exact outgoing lexical source edge count
print(evidence.scanned_positions) # one original _edges scan per codepoint
analyses = evidence.analyses     # complete immutable lexical alternatives
```

The already-materialized source graph drives the ranking computation and
the admission signal. Strategy threshold is fixed at k>=4, max_parts>=3
and source edges >= max(24, 2*len(word)). This is a lexical congestion
heuristic, **not** a learned or calibrated probability of correct morphology.

For one ordinary request `tokenizer.analyze(word, top_k=k)` returns exactly
the historical result tuple and does not retain evidence in a global cache.
The call delegates to the same single-scan implementation.

## Multiple consumers: full decision and routing without another scan

When the same word needs alternative ranks, conservative abstention
decisions and token routing, request all derived information once.

```python
from tokenizer_engine.adaptive_compounds import AdaptiveCompoundTokenizer
from tokenizer_engine.adaptive_prepared import prepare_adaptive_compound

tokenizer = AdaptiveCompoundTokenizer({"skog": 20, "väg": 15})
prepared = prepare_adaptive_compound(tokenizer, "skogsväg")

# No more original lexical scans are performed by these methods.
strategy = prepared.strategy
edge_count = prepared.source_edge_count
top1 = prepared.analysis_top_k(1)
safe = prepared.decision_top_k(3)
snapshot = prepared.snapshot

# snapshot is an ordinary CompoundSnapshot accepted by compile_route_depths.
```

The adapter uses one full-width `analyze_with_evidence(top_k=16)`, builds
the original known-word-safe `CompoundDecision` and byte-exact SHA256,
and exposes the **existing** `CompoundSnapshot`. It never calls
`analyze`, `decide` or `prepare_compound` again; a known word collision
still abstains and retains the unsplit form.

**Keep the cost contract explicit:** building the full 16-beam snapshot
is eager work, so use it only for repeated downstream consumers.
For a one-off ordinary tokenizer request prefer the original
`CompoundTokenizer`; for known dense lexical workloads the explicit
`BoundedCompoundTokenizer` already has a measured component win.
A caller can inspect all results, but this does not establish a new
Swedish word-sense model or faster LM inference.

## Evidence and reproducibility

See the [frozen protocol](../experiments/adaptive_compound_ranking/PROTOCOL_028.md),
[pre-declared amendments](../experiments/adaptive_compound_ranking/AMENDMENT_028_01.md),
[full positive and negative results](../experiments/adaptive_compound_ranking/RESULTS_028.md),
[405 original individual timing samples](../experiments/adaptive_compound_ranking/receipt_028_initial.json),
and [independent receipt auditor](../experiments/adaptive_compound_ranking/audit.py).
All three candidate runs have no trained models or external publisher text.
