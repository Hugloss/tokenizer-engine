# EXP043 — Reuse complete codec routes across exact repeated batch words

Use the explicit route compiler when several occurrences of the **same
exact word** need the same encoder+decoder and multiple ranking depths.
It combines the already merged EXP033 single-scan lexical batch with
EXP023's complete deterministic decoder-verified route compilation.
There is no hidden process-global cache or new tokenizer default.

~~~python
from tokenizer_engine.streaming_batch import prepare_streaming_batch
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.compiled_route_batch import compile_streaming_route_batch

splitter = StreamingCompoundTokenizer({"skog": 30, "väg": 25})
prepared = prepare_streaming_batch(
    splitter, ("skogsväg", "skogsväg", "okänt")
)

# Caller owns deterministic, unchanged encode/decode callbacks.
encode = lambda text: [1000+b for b in text.encode("utf-8")]
decode = lambda ids: bytes(i-1000 for i in ids).decode("utf-8")

plan = compile_streaming_route_batch(
    prepared, encode, decode, depths=(1,3,8,16)
)
first = plan.route_at(0, 3)
second = plan.route_at(1, 3)
assert first is second
assert plan.route_for_word("skogsväg", 3) is first
assert decode(list(first.ids)) == "skogsväg"
assert plan.unique_count == 2
assert plan.occurrence_count == 3

# Physical codec calls are the total one-time calls across UNIQUE plans;
# every route_at/route_for_word read is callback-free.
encoded_calls = plan.physical_encoder_calls
decoded_calls = plan.physical_decoder_calls
~~~

The returned `CompiledStreamingRouteBatch` is an immutable
pickle-compatible dataclass retaining the exact original
`PreparedStreamingBatch` and tuple of original `CompiledRouteDepths`
objects. Its original-order and exact-surface accessors return the
**identical full public `CompoundTokenRoute`** for duplicate occurrences,
with unchanged IDs, Unicode byte fidelity, known-word protection,
lexical collision abstention, original candidate evidence, reasons and
logical callback counters. The input snapshots may be passed to another
compiler with a **different codec**, creating separate plans and no
cross-codec shared state.

The compiler accepts any deterministic, context-free codec callback pair
that satisfies the original byte-exact decoder contract. A changed codec
must be compiled separately. A failed high-depth candidate can reject
full-depth compilation even if one shallow direct call might have
succeeded; this is the unchanged EXP023 **eager validation limitation**.
If a caller wants only one direct route, use `route_word` or
`compile_route_depths` individually and do not pay batch index overhead.
Malformed types, depths, Unicode, decode results, callback outputs and
budgets fail via the same original checks.

## Measured scope and limitations

The exact-source, two-core frozen experiment tested both a **cheap
reversible byte-ID codec** and actual **SentencePiece 0.2.1 BPE C++
encoder/decoder callbacks** using a BPE model trained from fictional
authored text with exact byte fallback. For fourfold repetition, the
real BPE arm delivered **2.643×–2.802×** cold speedup on sparse,
Unicode and unknown examples; dense ambiguous words improved only
**1.181×–1.182×** because lexical ranking still dominates. The
all-unique control was **1.002×** (neutral) in one seed but **0.943×
(regression)** in the other.

The original 2-seed, 2-codec experiment retained **280 individual raw
timings** and **3,264 exact public routing comparisons**. Read the
[precommitted protocol](../experiments/batch_codec_routes/PROTOCOL_043.md),
[full results](../experiments/batch_codec_routes/RESULTS_043.md),
[raw seed-0 receipt](../experiments/batch_codec_routes/receipt_043_seed0.json),
[raw seed-123 receipt](../experiments/batch_codec_routes/receipt_043_seed123.json),
[independent source/timing auditor](../experiments/batch_codec_routes/audit.py)
and [component ledger](COMPONENT_BENCHMARK_EXP043.md).

Both jobs trained the same authored text and produced the same route
output hashes, but **model-file hashes differed**. Preserve both distinct
model identifiers; no exact model byte reproducibility, natural Swedish
quality, language-model loss, production vLLM throughput or peak-RSS gain
is established. The BPE experiment measures reversible candidate
routing, not language-model inference. This caller-owned batch API remains
explicitly opt-in.
