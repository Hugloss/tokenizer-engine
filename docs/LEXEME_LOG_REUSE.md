# EXP026 — Optional reusable lexical score terms

`CompoundTokenizer.lexeme_log_weights` exposes an immutable **caller-visible
view** of the original lexeme's `math.log1p(frequency)` values. Derived
terms are built **only on first explicit access** and stored internally as a
plain picklable dictionary. A later access creates an inexpensive read-only
proxy over the same retained values; no expensive logarithms are recalculated
by the accessor.

The **default** `analyze` and `decide` implementations are intentionally
unchanged. They do *not* substitute this optional mapping into the original
dynamic-programming scoring loop.

```python
import math
from tokenizer_engine.compounds import CompoundTokenizer

splitter = CompoundTokenizer({"skog": 20, "väg": 15})
# Optional: compile the original lexical score terms when a consumer needs them.
terms = splitter.lexeme_log_weights
assert terms["skog"] == math.log1p(20.0)
assert dict(terms) == dict(splitter.lexeme_log_weights)

# Exact Unicode/routing semantics stay under the old conservative analyzer.
assert splitter.analyze("skogsväg")[0].verify_round_trip()
```

The public mapping is a read-only scoring resource, *not* a calibrated
probability, lexical sense choice or grant of source-data rights. Access
once and retain the view for repeated consumer-side operations. Modifying the
original input dictionary after tokenizer initialization does not change it.
Both cold and lazily initialized objects remain pickleable.

## Negative evidence: eager reuse was not promoted

The [frozen protocol](../experiments/lexeme_weight_reuse/PROTOCOL_026.md)
and [complete results](../experiments/lexeme_weight_reuse/RESULTS_026.md)
preserve two exact-checkout, two-core runs comparing the historical per-path
`math.log1p` work against an eager precomputed field. All 2,192 parity
comparisons passed across two successful runs, but none of the five tested
scenarios exceeded the frozen 1.05× speedup threshold. Constructor latency
regressed in both attempts. The source change was **rejected** and the
original hot-path scoring restored before merge.

The public opt-in inspector does not claim performance benefit for standard
compound routing; it only makes derived terms inspectable and reusable by
explicit consumers.
