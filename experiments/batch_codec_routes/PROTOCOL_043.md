# EXP043 — Reuse complete codec-routing evidence across repeated batch words

**Frozen before implementation, benchmark and model training.** Source base
`Hugloss/tokenizer-engine` main
`3af075605244a93d1dfdce8e7aab855af235bef9`.
Unrelated active PRs #56 (ranking), #57 (UTF-8) and #58 (compact
contextual views) own their respective modules. Do not edit them or
original `CompoundTokenizer`, `StreamingCompoundTokenizer`,
`prepare_streaming_batch`, `compile_route_depths` or `route_decision`.

## Hypothesis and public API

EXP033/035 already prepares exact lexical snapshots once for each
distinct batch surface. EXP023 separately compiles the full codec-routing
candidate trace and immutable depth replay **for one word and one codec**.
However, callers needing the identical routing depths for *every repeated
occurrence* still compile the same codec trace once per occurrence.

Introduce task-neutral, opt-in, standard-library
`compile_streaming_route_batch(prepared: PreparedStreamingBatch, encode,
decode, *, depths=(1,3,8,16), protect_known_words=True,
max_token_ids=65536)` -> immutable `CompiledStreamingRouteBatch`.
Compile exactly one `CompiledRouteDepths` for each already prepared
**distinct original surface**, in the original `unique_words` order.
Expose public retained `prepared`, `unique_plans`,
`physical_encoder_calls`, `physical_decoder_calls` and
`route_at(position,depth)` / `route_for_word(word,depth)`.
Preserve each full original `CompoundTokenRoute` **exactly**, including
alternative candidates, known-whole-word collision protection, Unicode
byte checks, callback counter semantics, IDs, accepted/rejected reason,
and k-depth trace. No lexical source or codec callback is run on lookup.
Do not expose a global shared codec cache; caller owns exact codec
identity/lifetime and an unchanged deterministic encoder+decoder.

The new batch-route compiler must reject invalid depths, unknown words,
out-of-range positions, malformed callbacks and token budgets, including
an empty prepared batch. Explicit pickle compatibility is desirable,
but never silently mutate or trust a foreign codec. Full-depth eager
validation of higher candidates can fail when shallow routing would
succeed: retain original `route_word` and direct depth APIs.

## Frozen comparison arms

Compare **equal useful work**, including cold lexical preparation and
all codec compilation:

- A: `prepare_streaming_batch` once per timed arm, then independently
  `compile_route_depths` **for every original occurrence**, returning
  k1/3/8/16 original public outputs for every occurrence.
- B: `prepare_streaming_batch` once per timed arm, then compile each
  unique word's complete codec trace through the new API and replay
  k1/3/8/16 for every occurrence.

Both arms return exactly the same complete public routes, including
logical per-call counters, and must pass source-identified strict
encode/decode byte-exact checks. Separately instrument **physical**
encoder/decoder callbacks (counts A and B), not estimated cache hits.

Freeze five EXP033 authored synthetic cohorts: sparse repeated (16
distinct × 4), dense repeated (3 × 4), Unicode repeated (12 × 4),
unknown repeated (16 × 4), and **all-unique sparse negative control**
(16 × 1). Do not select or exclude cases after measuring.

Codec comparisons:
1. Cheap deterministic reversible byte-ID codec with explicit
   accepted-compound token controls, no artificial hashing delay.
2. Actual **SentencePiece BPE** trained *once before measurement* from
   entirely authored fictional words. Freeze `sentencepiece==0.2.1`,
   Python 3.11, BPE vocab-size 512, `byte_fallback=True`,
   `hard_vocab_limit=False`, character coverage 1.0, disable
   BOS/EOS/pad, fixed training order and trainer settings. Record trained
   model SHA256, exact training text SHA256 and realized vocabulary.
   Never represent a synthetic trained codec as a state-of-the-art or
   production pretrained model. No LM training or inference.

All benchmark inputs must have strict roundtrip UTF-8 under both codecs.
Keep lexical tokenizer initialized per benchmark arm, model training
**outside all timed arms**, and duplicate original output comparisons.
Perform 7 deterministically alternated A/B rounds per 5 cohorts × 2
codec families × two independent hash seeds 0/123, 2 pinned CPU cores,
Python 3.11: **280 raw individual nanosecond timing observations**.
Archive all original raw timings without outlier filtering; no
unsupported cross-seed median pooling. Include full cold construction
cost and all-unique regression. Primary opt-in component performance
guard: four repeated cohorts each >=1.05× within **both codecs and both
seeded runs**, all public route equalities exact, observed physical
callback reduction on every repeated cohort. Failure remains negative
evidence; do not make a default policy change.

## Independent qualification and limitations

Run original API and compatibility tests at two hash seeds; verify real
SentencePiece roundtrips and all k-depth route equality, known-word
safety, Unicode/empty/NUL (byte codec), different codec instances
without cross-cache contamination, and pickle/immutable result behavior.
Pinned original Git checkout/fixture/code SHA256 identities, full timing
receipt, full callback accounting and independent corruption/mutation
auditor are required before promotion of the opt-in API.

No licensed Swedish corpus, true natural repetition distribution, learned
word-sense accuracy, real compound-boundary gold, causal bits-per-byte,
LM inference throughput or peak RSS memory is measured. Source names,
rights and codec provenance are independent from byte-exact correctness.
