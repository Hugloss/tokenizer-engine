# EXP028 — One lexical scan, adaptive ranking; mixed-workload guard failed

**Overall result: mixed/negative for automatic selection.** This is an opt-in
public diagnostic and multi-consumer reuse API, not a replacement of the
unchanged original `CompoundTokenizer`, the EXP027 explicit bounded analyzer,
or a claim about trained language models.

## Frozen protocol and pre-timing admissions

- [Original predeclared protocol](PROTOCOL_028.md) freezes the source/fixture
  identities, strategy threshold, 3-arm 9-round timing, exact parity and guard.
- [Amendment 01](AMENDMENT_028_01.md) was written **after** first failure but
  **before** the source-overhead repair and second comparative run. It preserves
  the original failing receipt, reuses all frozen workloads and prohibits
  changing the selection threshold in response to results.
- [Amendment 02](AMENDMENT_028_02.md) separately adds a prepared multi-consumer
  public adapter, with no claimed component latency gain, no second lexical scan
  and no modification to the measured adaptive analyzer source.

The admission rule stayed `top_k >= 4`, `max_parts >= 3`,
`source_edge_count >= max(24, 2 * len(word))` throughout. All original
`analyze` and inherited conservative `decide` output semantics are retained.

## Actual independent source-pinned GitHub runs

| Receipt / exact checkout | First adaptive implementation | Dense vs original | Sparse vs original | Unicode vs original | Unknown vs original | Cold vs original | Predeclared guard |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Initial](receipt_028_initial.json) — [run #49324998740](https://github.com/Hugloss/tokenizer-engine/actions/runs/49324998740) | Python `for` source enumeration and counted edges | **6.078×** | 0.911× | 0.921× | 0.886× | 0.993× | **FAILED** |
| [Unplanned repeat](receipt_028_unplanned_replication.json) — [run #49325465096](https://github.com/Hugloss/tokenizer-engine/actions/runs/49325465096) | Exactly the same module SHA256 as initial; re-triggered by committing amendment | **5.929×** | 0.917× | 0.917× | 0.887× | 1.002× | **FAILED** |
| [Amended fast-path](receipt_028_empty_fastpath.json) — [run #49325503767](https://github.com/Hugloss/tokenizer-engine/actions/runs/49325503767) | Original list-comprehension source build; count existing groups; return unknown directly when no edges | **5.632×** | 0.913× | 0.911× | **1.344×** | 0.994× | **FAILED** |

All three runs used exactly two CPU affinity cores [0,1], Python 3.11.18,
hash seed 0, the unchanged **authored fictional** five-workload fixture from
EXP026/027 SHA256 `7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8`,
and nine deterministically rotated three-arm rounds per workload.

Each complete receipt contains **45 original timing triplets / 135 individual
timing samples**, exact original/EXP027 baseline source SHA256s, the candidate
source commit and SHA256, and 2,192 complete public decision/analysis parity
checks (1,096 vs each existing reference). **Across all three successful
runs, 405 original timing observations and 6,576 full-output equality
checks are preserved**. Original observed bad results are not overwritten or
silently relabeled as successes. The unplanned same-source replay is retained
separately instead of treated as an independent tuned implementation.

## What the actual measurements establish

- **Dense-path engineering can still be ~5.6–6.1× faster** using exact
  bounded-key ranking on the frozen high-ambiguity pseudowords.
  The final amended adaptive dense speed was 99.54% of the explicit
  bounded-only implementation's speed in that run.
- **The predeclared adaptive general-purpose guard fails on *every* run.**
  Sparse and Unicode cohorts regress by roughly 8–9% in both tested source
  variants, despite a single trie source traversal. The first implementation
  also regressed on unknowns. Thus neither variant is eligible to replace
  normal `CompoundTokenizer` or to auto-select by default.
- **The revised empty-graph shortcut gives a narrow measured win:**
  the last run's completely unknown authored cohort improved 1.344×
  against the unchanged default; the same amended dense cohort improved
  5.632×. The full mixed-workload regression remains negative.
- Dynamic programming, especially dense competing paths, dominates some
  workloads; Python-level source metadata accounting and wrapper overhead
  can dominate others. Removing one lexical scan is useful but not sufficient
  to guarantee faster end-to-end linguistic analysis.
- The separate [prepared adapter](../../docs/ADAPTIVE_COMPOUND_RANKING.md)
  exposes complete ranked and conservative decision evidence **without a
  second source scan**, but **has not been timed for a model-quality or
  production end-to-end speedup**. Its one-scan/byte-parity tests are API
  correctness controls, not another benchmark winner.

## Independent qualification and next test

[Independent receipt auditor](audit.py) checks every pinned original source
blob, authored fixture SHA, 405 raw timing samples, all medians, 6,576 parity
counts, admission metadata and three original failed guard outcomes. Mutations
to any essential evidence fail closed. [Public API tests](../../tests/test_adaptive_compounds.py)
and [prepared-snapshot tests](../../tests/test_adaptive_prepared.py) prove
Unicode/UTF-8, strict input admission, known-word abstention, exactly one
`_edges` callback per codepoint, pickleable immutable evidence and full
downstream `CompoundSnapshot` compatibility.

The next independent algorithmic experiment should evaluate *per-state
rank saturation* to avoid the overhead of calculating a global selection
signal on every simple word, not optimize this failed threshold against
the same frozen fixture. Do not mix synthetic lexical CPU savings with
real Swedish morphology, WSD, causal loss, token fertility or vLLM throughput.
