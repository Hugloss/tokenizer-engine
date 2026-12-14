# EXP026 — Reuse immutable lexical score terms

`CompoundTokenizer` now computes each lexeme's `math.log1p(frequency)`
**once at construction** and shares the same binary64 term across its original
surface, productive `-s-`/`-e-` linkers and final-e elision candidates.

Original ranking state capacity, score addition/subtraction order, stable
sorting, unknown fallback, known-word ambiguity protection, token stream
verification and the original `decide(top_k=k)` internal 16-beam remain
unchanged. No model is downloaded and no external dataset is included.

## Public, reusable evidence

```python
import math
from tokenizer_engine.compounds import CompoundTokenizer

splitter = CompoundTokenizer({"skog": 20, "väg": 15})
terms = splitter.lexeme_log_weights    # stable, read-only mapping
assert terms["skog"] == math.log1p(20.0)
assert dict(terms) == dict(splitter.lexeme_log_weights)

# The same precomputed term is reused for surface "skog" and linked "skogs".
assert splitter.analyze("skogsväg")[0].verify_round_trip()
```

Each public access returns a read-only view over construction-time lexical
scoring evidence. It is not a language-model probability, calibrated frequency,
surface-level posterior, permission to copy a source lexicon or automatic
invalidator for caller-mutated private tokenizer fields. The original weights
do not change when the caller mutates their input dictionary after construction.

This is primarily valuable when the same initialized tokenizer analyzes many
words or highly ambiguous words admitting repeated partial paths. Its cold
initialization overhead and no-match control must be measured independently.

## Measuring and interpreting the change

See [the preregistered EXP026 protocol](../experiments/lexeme_weight_reuse/PROTOCOL_026.md)
and [complete results](../experiments/lexeme_weight_reuse/RESULTS_026.md).
The benchmark compares the exact original implementation loaded from a pinned
Git revision with the candidate version, across synthetic sparse, dense, Unicode,
no-match and constructor workloads using exact output parity and two CPU cores.
Do not infer a production speedup or a better tokenizer from this component.
