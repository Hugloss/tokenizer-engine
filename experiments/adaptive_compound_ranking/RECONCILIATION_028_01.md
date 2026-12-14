# EXP028 reconciliation — concurrent WSD007 main and research atlas

WSD007 advanced tokenizer-engine main to
`8049c45c86a4973daba6093472acc14eb50ddd88` while EXP028 was in progress.
The original frozen EXP028 baseline is still
`5df0f587ec788fb1938d765484b76a477e30e608`; this separate main merge
does **not** retime or replace any original benchmark output.

## Failure and resolution

[Initial combined-state attempt #49326878234](https://github.com/Hugloss/tokenizer-engine/actions/runs/49326878234)
and [repeat #49327116665](https://github.com/Hugloss/tokenizer-engine/actions/runs/49327116665)
both passed all focused EXP028 public/receipt tests on their checked-out
branches before reporting a documentation merge conflict in
`docs/RESEARCH_ATLAS.md`. Main already added the canonical EXP027 table row,
while the EXP028 branch independently added an EXP027 row and its new EXP028
row near the same source anchor. This was an **actual overlapping prose
hunk**, not a runtime ranking or test failure. Both unsuccessful merge
attempts remain recorded and are not called successful merges.

To reconcile, the EXP028 branch adopted the latest main's full research
atlas and canonical EXP027 row, then inserted its single EXP028 row;
`README.md`, `COMPONENT_BENCHMARKS.md` and `RESEARCH_REVIEW.json` were
also combined with the latest main, preserving **WSD007** and all historical
source-scoped study IDs. A Git tree based on latest main then overlaid only
the PR's 19 actual changed files, creating the **two-parent merge commit
`a8b2e9c086ca9604554e66f7fbdee37f6aebfc45`**. This retained both
the historical EXP028 original source commits/receipts and all latest
independent WSD007 content. Neither default/EXP027 tokenizer source changed.

## Exact combined-tree post-review

[Successful final exact-checkout run #49327510894](https://github.com/Hugloss/tokenizer-engine/actions/runs/49327510894):
Python 3.11.18, Linux affinity [0,1], hash seeds 0 and 123, **80/80
focused tests per seed (160/160 total)**, no failures or skips.
The full archived 3×135 source-pinned timing samples independently audit;
all three mixed-workload guards remain failed. The combined source-derived
research inventory passed `--require-reviewed`: **36 reviewed study
directories, 38 evidence families, zero unreviewed**; both
`experiments/adaptive_compound_ranking` and
`experiments/swewic_paired_comparison` are retained.

Temporary Actions workflows removed after verification; no recurring hosted
CI burden. This post-review qualifies one **opt-in** experimental strategy
diagnostic and its one-scan prepared-decision API. The default analyzer
continues to be the original implementation because the synthetic
regression controls failed. No real Swedish, WSD, LM-quality, token efficiency
or full-model production performance is claimed.
