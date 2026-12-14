# EXP026 — Negative default-cache result and opt-in score evidence

Status: **completed; eager log-weight caching NOT promoted.** Historical initial baseline: `73fd300d64226094a8ff850f3235cc982336c2a8`. Experimental branch commits `a8344966af509c22dec9aad5c35867a4a448ce27` and `76bdffe61c9a6bd23540722599dd1cc5221feb82` are retained in git history. The final package default `analyze/decide` is source-faithful to the baseline, with only a *lazy explicit scoring inspector* added.

## Exact GitHub runs

- [First full successful exact-checkout run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49318030862): Python 3.11.18, two CPU affinity cores, nine paired rounds/scenario; 1096 full public parity checks passed. This run used the first eager cache implementation, which placed a `MappingProxyType` on the tokenizer and exposed a potential pickle regression.
- [Second full successful exact-checkout run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49318380295): same exact authored fixture and two-core configuration, 1096 parity checks passed. The candidate changed internal storage to a picklable plain dict; public read-only views remained available.
- [Intermediate failed run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49318296955): the public-view identity test had not been updated after switching to ephemeral proxies (one failing test). The failure was corrected and the second full run passed. Do not silently count the intermediate run as successful.

## Frozen paired performance results

`baseline_median_ns / candidate_median_ns`; >1.05× required for success, with exact parity. All original 180 individual timing samples and source hashes are in two unchanged JSON receipts.

| Authored workload | First run | Second run | Decision |
|---|---:|---:|---|
| sparse_decide | 1.036× | 1.010× | Below 1.05× both runs |
| dense_decide | 1.012× | 1.008× | Below 1.05× both runs |
| unicode_analyze | 1.011× | 1.013× | Below 1.05× both runs |
| unknown_decide | 1.001× | 1.003× | Below 1.05× both runs |
| cold_construct | 0.898× | 0.908× | Regressed both runs |

**Both runs:** 5 workloads × 9 pairs × 2 implementations = 90 individual samples per run; 180 stored overall. Initial-cache construction was approximately 10–11% slower. All other measured gains were below 5%; no predefined performance threshold passed.

## Interpretation and final decision

Caching `math.log1p(frequency)` removes one repeated C math call per DP extension, but the cost of Python path construction, candidate-bucket sorting and route validation dominates the observed workloads. This experiment measured **tokenizer lexical component costs only**; not SentencePiece encoding throughput, real Swedish sense correctness, downstream classification or causal language-model bits-per-byte.

**Reject compulsory eager caching.** Return the original default DP unchanged, preserving legacy scores and cold initialization. Keep a safe opt-in `CompoundTokenizer.lexeme_log_weights` accessor, which computes once only when a consumer explicitly asks for public derived score terms and stays pickleable. This accessor's benefit in a downstream consumer is not measured by the rejected eager-cache receipts.

Next performance experiment should target repeated bounded per-state bucket sorts, with a separate preregistered protocol, exact old-vs-new tie/equality controls, and a negative low-ambiguity cohort. No historical receipt or open WSD006 code was modified.
