# EXP031 — Reuse complete conservative decisions from one source scan

Use the new prepared streaming adapter when the same word needs
both lexical strategy/source diagnostics and a complete conservative
routing decision across multiple ranking depths.

~~~python
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.streaming_prepared import prepare_streaming_compound
from tokenizer_engine.compiled_route_depths import compile_route_depths

splitter = StreamingCompoundTokenizer({"skog": 20, "väg": 15})
prepared = prepare_streaming_compound(splitter, "skogsväg")

# Immutable public original-shaped evidence: no additional trie scan.
snapshot = prepared.snapshot
lexical_work = prepared.source_edge_count
local_bucket_promotions = prepared.promoted_state_count
ranked = prepared.analysis_top_k(8)
safe_decision = prepared.decision_top_k(3)

# Existing compiled consumer API works directly with snapshot.
# compiled = compile_route_depths(snapshot, encode, decode, depths=(1,3,8,16))
~~~

One call to the original source _edges per input codepoint derives
full-width ranked hypotheses. A shared, task-neutral
compile_compound_snapshot_from_analyses helper constructs the exact
original known-whole-word-safe decision and the same SHA256 snapshot
from already-ranked 16-candidate evidence. The existing EXP028
prepare_adaptive_compound now uses the same helper, rather than a
separate copy of conservative decision-building logic. No classifier,
publisher database, pretrained model, source rescan or global cache
is required. The original CompoundTokenizer, BoundedCompoundTokenizer,
AdaptiveCompoundTokenizer, StreamingCompoundTokenizer ranking and
prepare_compound paths remain unchanged.

**Do not manufacture provenance:** the shared constructor validates
available word/UTF-8 structure and exact safe decision shape; it
cannot independently attest that a maliciously forged ranked tuple
came from a given lexicon without repeating analysis. Call it on
trusted full-width evidence from the original tokenizer instance.

## Performance scope

An exact-checkout benchmark on 2 CPUs and four separately fixed
fictional cohorts reduced original _edges calls from 2n to n and
measured **1.604× sparse, 1.977× dense, 1.621× Unicode and
1.380× unknown** speedups over the *equivalent* two-pass workflow.
The 108 original nanosecond timing samples and 440 public-output
equalities are archived. The cheaper original snapshot-only path
was generally faster than the new API when diagnostic evidence is
not required, so keep that path for one-shot snapshots.

[Preregistered protocol](../experiments/prepared_lexical_reuse/PROTOCOL_031.md),
[full results](../experiments/prepared_lexical_reuse/RESULTS_031.md),
[complete raw receipt](../experiments/prepared_lexical_reuse/receipt_031.json),
[independent source auditor](../experiments/prepared_lexical_reuse/audit.py).

This is a Python lexical component/evidence reuse experiment,
not real Swedish morphology, learned word sense selection, a
causal language-model improvement or production inference throughput.
