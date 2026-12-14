# EXP033 — Opt-in repeated-word preparation reuses exact lexical evidence

**Result: positive on repeated authored words, negative on unique controls.**
The source-identical experimental implementation `prepare_streaming_batch`
consumes the original word iterable once, prepares each exact surface once,
then exposes immutable `at(position)` and `for_word(word)` access.
The ordinary streaming and default tokenizer implementations are unchanged.

## Frozen protocol and qualification

[Original preregistration](PROTOCOL_033.md), base
`ee3421541eb4fda709b70e2ee1e0618e19171e8c` (EXP031).
[Successful exact-checkout run #49369973835](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369973835)
measured implementation `bd0ab0bdf79ec2d34af8e4b1ea4648f6fb3be04f`
on Python 3.11.18, hash seed 0, CPU affinity **[0,1]**.
The candidate benchmark was committed before the successful run.

The original paired arms perform identical useful work: prepare all
occurrences, return original SHA256/16-beam conservative snapshots, and
consume k3 decisions. **Both arms pay cold construction cost per timed call.**
Seven rotated two-arm rounds per five fixed fictional cohorts give
**70 unselected original individual timing observations**.
All **408 exact public snapshot and decision comparisons** passed.
No real Swedish corpus or external publisher data is included.

| Original authored workload | Direct all-occurrence preparation | Explicit unique-word batch | Speedup | Observed lexical source calls |
| --- | ---: | ---: | ---: | ---: |
| Sparse, 16 words × 4 | 1.699 ms | 0.552 ms | **3.075×** | 448→112 |
| Dense, 3 words × 4 | 23.364 ms | 5.923 ms | **3.944×** | 192→48 |
| Unicode, 12 words × 4 | 1.247 ms | 0.418 ms | **2.980×** | 288→72 |
| Unknown, 16 words × 4 | 0.853 ms | 0.339 ms | **2.514×** | 512→128 |
| **Unique-only negative control**, 16 × 1 | **0.428 ms** | **0.449 ms** | **0.953× regression** | 112→112 |

Original full nanosecond samples, unrounded medians, selected cohort SHA256,
tested Python, original source SHA256s, physical callback counts and exact
public equality counts are archived in [receipt_033.json](receipt_033.json).
The [independent auditor](audit.py) recomputes all medians, source identities,
cohort identities and callback totals, and refuses falsified complete evidence.
The explicit all-unique regression **must not be discarded or replaced by a
pooled favorable median**.

### Failed preflight attempts retained

[Run #49369831045](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369831045)
and [run #49369882060](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369882060)
stopped **before any timing** because the authored dense/Unicode lexicons
contained one-character entries, which the original tokenizer correctly
rejects (`min_lexeme_length=2`). We replaced those entries with valid
two-character lexemes without modifying the new implementation or the
preregistered four repeated cohorts, 1.05× guard, unique negative control,
round count, or output-equality requirements. The successful run is the
first **completed** comparison. Both failed workflow receipts remain visible
rather than being presented as valid measured performance evidence.

## Engineering decision and scope

**Keep batch preparation explicit and opt-in.** It is useful when repeated
exact surfaces amortize complete lexical ranking across consumers, and the
caller wants all immutable derived snapshots/diagnostics. For unrelated or
unique-only words, use `prepare_streaming_compound` or the original one-shot
path; this batch introduced a measured 4.7% regression on the unique control.
No implicit global lifetime cache is authorized, and each individual
`StreamingCompoundTokenizer` remains semantically unchanged.

Fourfold repetition is deliberately constructed; it does not establish
repeat rates in production corpora, natural Swedish compound boundaries,
semantic WSD selection, cold-memory costs, tokenizer vocabulary efficiency,
causal language-model bits-per-byte, SentencePiece latency, vLLM throughput
or real classification accuracy. The frozen experiment reports component
CPU work and exact public outputs only.
