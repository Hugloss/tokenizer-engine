# EXP048 — Cold source-pair crossover without an automatic cache

**Completed, qualification-only research.** No production code, existing
EXP045 `CompiledCompactSourcePair` implementation, root import, or
historical experiment receipts were changed. The result is a
**cohort-specific first observed cost crossover**, not an automatic
admission rule or a universal source-size threshold.

## Exact preregistered source, control and original timing evidence

[Preregistered EXP048 protocol](PROTOCOL_048.md) →
[successful original two-seed run #49386880442](https://github.com/Hugloss/tokenizer-engine/actions/runs/49386880442)
→ [all original 972 nanosecond timing values](RECEIPTS_048.json) →
[independent receipt, source-hash and corruption auditor](audit.py).

The original timed GitHub head is
`6b8e77bbfcae7720b7164d59b63c5c62a6baad18`.
Two independent GitHub Linux jobs used CPython **3.11.18**,
`PYTHONHASHSEED=0` and `123`, exactly **two pinned CPUs [0,1]**.
The frozen schedule has **three source families × nine fixed pair
counts (1, 2, 4, 8, 16, 32, 64, 128, 256)**. Each of the 27
original workloads per seed recorded **nine alternating timing pairs**,
three untimed warm-ups, GC disabled only during timed calls, all
original raw observations and no outlier deletion.
Total: **972 original observations**, 486 per seed. Raw medians and
ratios were never pooled across the two runner executions.

Each arm begins from the **same already prepared** EXP042 source and
compact focus instances. The baseline uses
`compare_compact_contexts()` for N cross-document pairs. The
candidate explicitly calls `compile_compact_source_pair()` exactly
**once for each cold timing sample**, then calls
`CompiledCompactSourcePair.compare()` for the *same* N pairs.
All nine feature values participate in every timed checksum. Neither
original document parsing nor compact source/mention construction is
included in either arm. No full-feature pair result is memoized.

## Three fictional source families

| Cohort | Distinct types, left/right | Shared types | Mentions per source | Independently checked feature vectors per seed |
| --- | ---: | ---: | ---: | ---: |
| `large_overlap` | 1,539 / 1,538 | **769** | 128 | **512/512** |
| `large_disjoint` | 1,539 / 1,538 | **1** | 128 | **512/512** |
| `small_overlap` | 99 / 98 | **49** | 32 | **512/512** |

These are all original, authored synthetic source strings. Each
completed job compared the cached route against BOTH the original
EXP042 comparator and WSD006
`compare_prepared_contexts()` for 256 timed-pair IDs **plus 256
independent grid controls**. Every complete nine-feature vector,
original source SHA256, accepted focus span and required UTF-8/Unicode
offset matched. Original fixture/code source hashes and all comparison
digests are pinned in `RECEIPTS_048.json`.

## Full frozen speedup matrix (direct / compiled; >1 means improvement)

| Number of exact pairs | Large overlap seed 0 | Large overlap seed 123 | Large disjoint seed 0 | Large disjoint seed 123 | Small overlap seed 0 | Small overlap seed 123 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1** | **0.954× regression** | **0.933× regression** | **0.958× regression** | **0.937× regression** | **0.851× regression** | **0.844× regression** |
| **2** | **1.622×** | **1.628×** | **1.479×** | **1.455×** | **1.016×** (below gate) | **1.028×** (below gate) |
| **4** | 2.533× | 2.510× | 2.153× | 2.064× | **1.148×** | **1.119×** |
| **8** | 3.521× | 3.424× | 2.822× | 2.655× | 1.212× | 1.209× |
| **16** | 4.417× | 4.265× | 3.286× | 2.978× | 1.264× | 1.194× |
| **32** | 5.110× | 4.771× | 3.631× | 3.363× | 1.278× | 1.222× |
| **64** | 5.603× | 4.776× | 3.723× | 3.252× | 1.298× | 1.244× |
| **128** | 5.710× | 4.949× | 3.721× | 3.155× | 1.301× | 1.249× |
| **256** | 5.995× | 5.101× | 3.805× | 3.203× | 1.314× | 1.274× |

The first **observed** pair count exceeding the predeclared
**1.05×** ratio under **both** independent hash seeds was:
**2** for large-overlap, **2** for large-disjoint and **4**
for small-overlap. This is a grid observation, not an interpolated
continuous crossing or a production configuration setting.
Later ratios need not be monotonic, and the 1-/2-comparison
regressions or nonqualified small results are mandatory evidence,
never excluded from the record.

## Interpretation and boundaries

The extra construction work builds the same small or large immutable
common vocabulary every time the pair is first used; reuse repays
that cost quickly in the large-vocabulary examples because otherwise
each comparison computes a large set intersection again. The
small source has a much lower intersection cost, so two comparisons
were **not enough to exceed the success threshold**. It still
improved under these artificial inputs from four comparisons onward.

Do not infer that **two** or **four** comparisons is a universal
threshold: CPU/allocator behavior, unique-token overlap, number
of source mentions and actual pair topology may change the result.
No learned adaptive gate, implicit cache, automatic admission policy
or runtime source-size classifier was implemented. Keep the existing
EXP045 API opt-in, with visible immutable evidence and source
object-identity checks.

This is **synthetic component comparison latency**, not improved
real Swedish word-sense prediction, compound segmentation, better
tokenization of compounds, causal language-model bits-per-byte,
peak process memory or vLLM throughput. All original negative
EXP038/042/045 receipts and their independent auditors remain
unchanged. A distinct external-dataset or model-objective
experiment would be needed before making language-quality claims.
