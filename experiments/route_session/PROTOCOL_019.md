# EXP019 — Word-and-codec scoped reuse of verified marker-free ID route evidence

**Frozen before implementation, timing or claims.** 2026-12-14; base main `03890064a542980593bd6d2b101caf2e62f1c66d`. Existing EXP018 exact compound-rank research is concurrent; this experiment must not alter any of its implementation or source. No training or licensed input.

## Distinct unsolved repeated work

Merged EXP016 `prepare_compound()` shares **lexical dynamic-programming** and a canonical full-width analysis across k=1,3,8,16 consumers. EXP017 `route_decision()` still calls `encode(surface)` and `decode(ids)` again for each consumer depth, even when **word and codec are unchanged**. Its cache is deliberately per route call, which makes these repeated expensive conversions unavailable to other consumers. Naive *global* caching would be unsafe across codecs, model versions, words or mutable state.

## Frozen public contract

Add an **opt-in** `tokenizer_engine.route_session.RouteReuseSession(word, encode, decode, ...)` in a new file, leaving `compound_routing.py`, original EXP014–018 code, original receipts and model behavior unchanged. This exposes:
- `route(decision, protect_known_words=True)`: exactly the existing `route_decision` behavior using already computed `CompoundDecision` and existing decoder/UTF-8 safety validation. No lexical rescans.
- `encoded_surfaces` and `decoded_ids`: read-only views of bounded, explicitly reusable derived results. `stats`: frozen counters of underlying encoder/decoder calls, cache hits, entry/ID budget skips. No new hidden global state.
- Scope fixed at construction: **one exact UTF-8 word and one deterministic context-free codec callback pair**, immutable bound references; reject different words, invalid caps or malformed callback inputs. Changing codec vocabulary/version requires creating a new session. Distinct codec instances must not share a session. No thread-safety claim.
- `max_cache_entries` and `max_cached_ids` prevent unbounded storage. If full, skip admission but preserve `route_decision` result. Encoder iterables are consumed at most `max_token_ids + 1` per cache attempt, invalid returned ID streams never silently accepted. No exception/failed decode caching.
- Separate physical `stats` from the original route's per-call `encoder_calls` and `decoder_calls`, whose meaning is unchanged.

## Frozen controls / negative cases

1. Equal entire `CompoundTokenRoute` (except expected callback accounting fields if a wrapper counts logically) across k=1,3,8,16 on an existing `CompoundSnapshot`; exact chosen IDs and bytes, candidate decisions, abstention, known-word protection preserved.
2. Same Unicode, NUL, emoji, unknown word, ambiguous compound and invalid-shorter-decode cases as EXP017.
3. No cross-word, cross-codec, mutable-vocabulary or implicit global cache. Two independent sessions must each encode/decode; forged different-word decisions fail closed.
4. Adversarial noninteger/negative/boolean token IDs, non-iterable encoder, empty ID stream for nonempty input, generator longer than budget, malformed decoded text and decoder exception continue to produce safe original behavior. Never cache failed values/exceptions.
5. Cold single route may regress due session creation/wrapper costs. Missing/low reuse may be a net regression; preserve this negative outcome and retain direct `route_decision` as default.
6. No source model, licensed dataset or natural-language sense claim. The session assumes callbacks are deterministic for its lifetime; make that explicit in docs and tests.

## Controlled experiment

- Authored 313 synthetic forms from the existing frozen compound fixture if available; one shared lexical snapshot **per word** in both arms. Fixed k=1,3,8,16, same codec instance *within each arm*, but fresh instances between paired arms and fresh session per word. Compare 1,252 complete route decisions and report exact chosen-route parity, encoder/decoder physical calls, and all cache hits.
- Two codec costs if benchmarkable: ordinary reversible cheap byte/character codec; a deliberately CPU-expensive deterministic codec, which is **not** a production tokenizer or LM. Compare repeated route baseline vs session using **9 interleaved paired 2-core timing rounds**, with original word/decision generation excluded equally from both arms. Also compare cold k=3 single decision and include cache build overhead.
- Freeze source identities, all raw paired timings, request counts, bench script SHA and failed cases in separate experiment-owned JSON receipt. Add independent auditor and **separate component benchmark row** only if a real optimization is measured.
- If the exact source fixture/dependencies cannot run, use a small independently authored synthetic fixture and **label the experiment provisional** rather than claim comparable EXP016/017 timing.

**No end-to-end tokenizer model or generative LM acceleration claim.** Merge only after isolated correctness checks and readable negative/caveat evidence.
