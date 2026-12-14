# EXP030 Amendment 02 — Earlier local promotion, separate heldout cohort

**Written before any second implementation or timing.** The original
[source-pinned run #49329019600](https://github.com/Hugloss/tokenizer-engine/actions/runs/49329019600)
measured 5.013× dense
speedup and improvements on every frozen workload against the original,
but only 81.40%
of bounded-only dense performance. Original protocol's 90%-of-bounded
guard **FAILED**; original 189 raw timing observations and 3,312 exact
outputs are frozen verbatim in receipt_030_initial.json and must never be
overwritten or reclassified as success.

## Separate mathematical optimization hypothesis

A bucket at size eight has already been repeatedly sorted several times.
Promote it to sorted-key insertion as soon as it has **four** retained
competitors instead, provided top_k >= 4, preserving exactly the original
stable comparison key, score accumulation, sort order, fallback, UTF-8
offsets and conservative decisions. No original lexical source rescan or
global cache. Singleton fast path and fully empty graph shortcut unchanged.
The different threshold is a **post-failure variant**; do not claim the
original preregistered guard was passed by the first trial.

The target is to reduce dense pre-promotion work while preserving positive
sparse, Unicode, shallow and unknown controls from the first source variant.
The second trial retains the original **seven** input scenarios in the
original 5+2 order, all identical. It appends **one new independently
authored stress cohort** (not viewed or tuned during original source trial):
`holdout_overlap_decide`, fixed seed 30031, lexical surfaces 2–5 Unicode
codepoints from alphabet {a,b,å}, bounded at 14 random draws per length
plus the explicit 2+-codepoint forms aa, aaa, aaaa, aab, aba, baa, bb,
bba, åa, aå, åå, åab and abå. Deterministic positive weights.
72 deterministic words of lengths 8, 10, 12 and 14 (fixed generator
state after lexicon creation), each repeated twice; max_parts=5 and
decide(k3) requests the original 16-beam internally. Benchmark
repetitions=3 and nine alternating three-arm rounds. Archive canonical
holdout fixture SHA separately; **do not modify** the historical
EXP026/027 SHA or original seven-scenario inputs. The heldout name
describes a new authored stress control, not externally collected Swedish
text and not a statistical guarantee.

Compare unchanged historical original and bounded sources vs revised
streaming implementation on the exact Git checkout, two CPU cores,
Python 3.11, hashseed 0, nine rotated triplets per 8 workloads
(216 new raw timing samples), all original full public k1/3/8/16
parity comparisons including the new cohort. New provisional tradeoff
guard: dense >=1.05× original and >=0.90× bounded speed; original
sparse/Unicode/unknown/shallow/cold all >=0.97× original, and new
authored holdout >=0.97× original. Existing medium results reported
unconditionally. Preserve both source versions, all negative evidence,
source identities, raw measurements, and no default promotion without
further real-world validation.

Future analysis must not silently use the first run's original dense
ratio as if it were the later candidate or tune again on the same
synthetic benchmark without further independent source cohorts.
