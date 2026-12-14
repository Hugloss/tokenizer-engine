# EXP030 — Exact streaming state-local bucket promotion

**Outcome:** Original eight-path promotion failed its frozen dense-relative
performance guard. A separately preregistered four-path amendment passed
its own guard. Both raw receipts and negative controls are preserved.
The proposed API remains opt-in; production default is unchanged.

## Before-run protocol and changes

[Original protocol](PROTOCOL_030.md) at frozen parent
14397ab81ba98e593110d8667cfd52827dfc8ebe established original/bounded/
streaming three-arm tests with promotion at eight retained paths and seven
fictional workloads. [Amendment 01](AMENDMENT_030_01.md) corrected the
impossible single-letter lexeme description before the first run, while
preserving the entire input contract.

After the first failed guard, [Amendment 02](AMENDMENT_030_02.md) froze a
different four-path promotion threshold and a separate 72-word synthetic
overlap cohort before any second source change or timing. This is a new,
explicit experimental variant; it does not turn the original failed run
into a success.

## Actual exact-checkout two-core measurements

Original [run #49329019600](https://github.com/Hugloss/tokenizer-engine/actions/runs/49329019600):
source commit 5039078fa276b50e896c086bffce9dc3e29ca03c,
7 workloads, nine rotated three-arm rounds each, **189 raw timing
samples and 3,312 exact full-public-output comparisons**. The first
variant improved all measured workloads versus original but achieved
only **81.40% of bounded dense ranking speed**, below the frozen 90%
guard; it was rejected as a general ranking replacement.

Amended [run #49329881621](https://github.com/Hugloss/tokenizer-engine/actions/runs/49329881621):
source commit a3dc2d588d31db491324f583ff6d748e551cb989,
8 workloads including new independent authored holdout, nine rotated
three-arm rounds each, **216 raw timing samples and 4,464 exact full
public-output comparisons**. The four-path variant achieved **92.02%
of bounded-only dense speed** and passed its separately frozen
no-regression guard.

| Authored workload | First 8-path vs original | Amended 4-path vs original | 4-path vs bounded |
| --- | ---: | ---: | ---: |
| Dense ambiguity | **5.013×** | **5.612×** | **0.920×** |
| Sparse decisions | **1.053×** | **1.059×** | 1.114× |
| Unicode analyses | **1.071×** | **1.061×** | 1.110× |
| Unknown words | **1.572×** | **1.591×** | 1.643× |
| Medium overlap | **1.076×** | **1.166×** | 0.868× |
| Shallow single analysis | **1.095×** | **1.092×** | 1.139× |
| Cold construction | **1.003×** | **1.006×** | 1.014× |
| Independent overlap holdout | Not included | **1.113×** | 1.008× |

All timings are matched comparisons within a single source-pinned run.
Python 3.11.18, Linux CPU affinity [0,1], hash seed 0.
The five historic EXP026/027 workloads preserve canonical fixture
SHA256 7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8.
The original default and EXP027 bounded implementation bytes equal the
pinned parent commit for each run. Each receipt retains the original
source SHA256, exact candidate commit, canonical fixture hashes, all
nine timing triplets per workload, and complete public parity evidence.

**Combined: 405 raw individual timing observations and 7,776 complete
public-output comparisons.** Archived [original receipt](receipt_030_initial.json)
and [amended receipt](receipt_030_early_promotion.json) are checked by an
[independent original-source receipt auditor](audit.py). The original
failing dense-relative result is retained.

## New reusable implementation

The explicit StreamingCompoundTokenizer scans the source trie only once
per codepoint. Its original-shaped analyze does not calculate global
density information. A singleton bucket is already sorted; competing
buckets use historical stable ordering, and only buckets with four
retained paths (and top_k >= 4) promote to sorted-key bisect insertion.
Keys are retained for only the lifetime of that analysis. The no-edge
fallback returns the exact original unknown evidence without DP.

The opt-in analyze_with_evidence method returns the same immutable
analyses with original source-edge count, scanned positions, promoted
state count and top-k, using only the source graph already scanned.
Inherited conservative decide and decoder-verified routing preserve
Unicode/UTF-8 offsets and whole-word collision protection. No hidden
global cache, publisher text or learned model is introduced.

## Scope of qualification

Exact source-checkout focused tests and independent receipt mutation
tests cover all public scores, ties, Unicode/NUL, budgets, source scans,
codec/snapshot compatibility, raw timing and negative controls.

**Release boundary:** Keep the new component explicitly opt-in. The
positive amended synthetic component result alone does not establish
real Swedish morphology, learned word sense selection, generative
tokenizer quality, causal language-model bits per byte or production
vLLM throughput. Preserve all unsuccessful attempts and limitations.
