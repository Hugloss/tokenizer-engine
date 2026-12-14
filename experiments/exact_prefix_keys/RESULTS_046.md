# EXP046 — Incremental exact structural rank-key reuse

**Status: original exact-checkout dense incremental result satisfies the
preregistered component gate; opt-in only, sparse regression retained.**

[Pre-run protocol](PROTOCOL_046.md) committed at
`8dab405bf21c9620fd6c3966960970f7b2f43bfa` before any
implementation or timing. Measured GitHub checkout:
`0611e07c05d4080960e3904e02ab13b2ba4d7f4f`, [original successful two-core workflow
#49385960179](https://github.com/Hugloss/tokenizer-engine/actions/runs/49385960179).

## What changed

New opt-in `compile_stable_compound_rank(...,
beam_strategy="ordered_prefix_keys")` extends the *accepted parent's
already-derived structural rank key* by one original source-edge identity
before `bisect_right` insertion. The full exact score, path count and
lexicographic tie metadata are still compared. A new source-edge path tuple
is allocated only if the complete ordering key fits within the bounded
destination beam. No EXP044 score-only acceptance guess or changed scoring.

The previous `"reference"` default, EXP039 `"ordered"` implementation,
full source graph, exact dyadic scores, Unicode/byte offsets, unknown-word
fallback and public `examined_updates`/`atomic_score_evaluations`
remain unchanged. The original source candidate graph is still visited
once per codepoint.

## Frozen original full-compiler timing

CPython **3.11.18**, exactly two CPU affinity cores **[0,1]**,
`PYTHONHASHSEED=0`, unchanged 64-word EXP034 synthetic
`sparse_mixed`/`dense_repeated`/`distinct_negative` cohorts, nine
alternating paired rounds per arm, no deleted outliers, end-to-end cold
word compilation **inside** the timer. Original [receipt_046.json](receipt_046.json)
contains **all 27 original timing pairs**, per-pair SHA256 and source/work
digests. Original SHA256 **`566444b43eee7af7a8fe340b05eb449f81c5f88f82508e8e2312ea4f571efc24`**.

| Frozen 64-word workload | EXP039 ordered median | EXP046 incremental median | Old/new |
| --- | ---: | ---: | ---: |
| Sparse mixed | **1.427878 ms** | 1.481782 ms | **0.9636× regression** |
| Dense repeated | 153.309971 ms | **81.202169 ms** | **1.8880× gain** |
| Distinct frequencies | 4.677014 ms | **4.646677 ms** | **1.0065×** |

**Dense gate >=1.05×: PASSED. Sparse no-regression control: FAILED
(3.64% slower).** The new strategy qualifies only for voluntary,
profiled dense-ambiguity workloads. Do not silently replace the default
or automatically choose a branch based on synthetic fixture identity.

## Component work and correctness

On the frozen representative dense source word, calls to the existing
`_rank_key` helper decreased **970→42**. This **is not a count of all
ranking operations**: the incremental path still constructs and compares
new full keys by extending shared immutable prefixes. The saved work is
avoiding repeated *whole-path walks* and allocating only admitted path
tuples. Original source edges **4,724**, DP expansions **80,559** and
atomic evaluations **4,724** for the dense 64-word arm all remain equal.

Original exact-checkout focused controls **PASSED**:
- EXP046 **10/10** with hash seed 0, and **10/10** with hash seed 123.
- Historical EXP039 **8/8**, EXP034 **7/7**, EXP018 numerical **16/16**.
- Exact public dataclass equality across all original 192 frozen words
  and all 27 paired rounds, both atomic reuse flag settings, Unicode,
  NUL, linking/edit cases, unknowns, invalid sources and exact k=1..16.

## Limitations and evidence

[Independent archival audit](audit.py) verifies the original raw
receipts, exact source Git blobs, all 27 individual observations,
independent timing SHA256s, negative controls and original output digest.
This is **one original synthetic CPU-run experiment**, not evidence of
general real Swedish morphology, learned BPE/Unigram fertility,
sentence meaning, end-to-end language-model latency, memory,
autoregressive bits-per-byte or vLLM throughput.

### Selection decision

**Use the new strategy explicitly, if a representative dense workload
benefits.** Retain `"reference"` as default and `"ordered"` as an
independent faster dense opt-in. Unlike EXP044, the new implementation
offers a materially measured incremental improvement, but its sparse
regression prevents unqualified promotion.

## Post-measurement incidental replay — kept separate

See [Amendment 01](AMENDMENT_046_01.md) and the [complete unpooled
replay receipt](receipt_046_replay1.json). A separately completed automatic
second run reported dense **1.8337×**, sparse **0.9880× regression** and
distinct-frequency **1.0268×**. All its 27 original paired observations,
source identities and output digests are retained. The official original
1.8880× result, 0.9636× sparse regression and frozen acceptance decision
are unchanged; **no pooled medians or posthoc cohort selection**.

## Final exact-checkout qualification and cleanup

[Combined latest-main verification #49387817819](https://github.com/Hugloss/tokenizer-engine/actions/runs/49387817819)
**SUCCEEDED** on the exact Git checkout after reconciling all completed
independent EXP040/043/045/047 and source-only quality work. Original
receipt and corruption tests **14/14**, separate incidental replay **8/8**,
EXP046 seed-0/123 tests **10/10 each**, EXP039 **8/8**, EXP034 **7/7**,
EXP018 math **16/16**, research inventory tests **50/50**, and the
standard-library package suite **304/304** with **zero failures, errors or
skips**. The research navigator identified **54/54 reviewed study
directories**. Three named optional PyTorch-only test modules were
**not executed** on the lightweight runner, not misreported as passing.

This independent final run performed **no new timing trials**, used the
original archived 27+27 measurements unchanged, and verified source
Git blobs and public results. The temporary branch-only GitHub Actions
workflow was deleted **after** success; no recurring hosted CI added.
