# EXP032 — Immutable context-set reuse: complete primary and replication results

**Decision:** keep the new API **opt-in**. The preregistered primary
**build-inclusive 1.05× gate failed**, and the unplanned full replication
did not qualify either. In particular, never turn this into a default
replacement for `compare_prepared_contexts()`.

## Exact-checkout provenance

- [Frozen protocol](PROTOCOL_032.md); implementation:
  [`context_sets.py`](../../src/tokenizer_engine/context_sets.py).
- Primary: [successful GitHub run #49369699366](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369699366),
  source commit `5d3ffd8ef7ebf31270ff5a408a92f549c4015346`,
  [all original raw timings](receipt_032.json).
- Unplanned, separately preserved complete replication:
  [successful run #49369781493](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369781493),
  source commit `1f26430786b621ebbff1acb03180321d1d2074e1`,
  [all repeat raw timings](receipt_032_replay1.json).
  The source-code, fixture and equality digest checksums are **identical**
  across these two executions; only unrelated documentation changed.
- Both use Python 3.11.18, hash seed 0, CPU affinity **[0, 1]**,
  exactly 9 alternating baseline/candidate timing rounds for each of
  three prespecified arms; no outliers removed.
- Exact parity: **512 forward/reverse comparison vectors** against both
  WSD006's existing method and an independent set-Jaccard reference
  on every execution. All nine named feature values and original offsets
  are unchanged. The public sets are `frozenset` values.

## Measured component latency (millisecond medians)

| Frozen arm | Primary baseline | Primary new | Primary ratio | Replay baseline | Replay new | Replay ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Warm four-consumer × 256 pairs | 5.569122 | 5.253484 | **1.0601×** | 2.927755 | 2.818671 | **1.0387×** |
| Build 64 sets + four-consumer × 256 pairs | 5.613475 | 5.399427 | **1.0396×** | 2.894255 | 2.880114 | **1.0049×** |
| One-off 256 independent pair comparisons | 1.416939 | 2.240784 | **0.6323× regression** | 0.724223 | 1.182613 | **0.6124× regression** |

These first **108 individual timing values** (9 × 2 arms × 3 scenarios ×
2 complete runs) are retained without pooling. The complete raw timing digests are
`76340932d34b9e32d4adb8bb4d37e3c4596fa87e4c6c88aa879a53a8962a1da9`
and
`949d78b093894d4472326ae38d28ffbcc66db813522aa6d1ef6cc6edbb42ba3c`.
Original source-byte identities remain in each receipt, not inferred from
any later code or documentation modifications.

## Five further complete, *unplanned* workflow replays

Updating the experiment's evidence files briefly triggered five additional
automatic executions of the original, still-enabled benchmark workflow.
Rather than silently discarding them, all **270 more raw timing values**
and exact checkout identities are archived together in
[`REPLAYS_032.json`](REPLAYS_032.json). These are not new preregistered
arms or an excuse to select the best run. Each complete receipt passed the
same 512-pair parity control and has identical source/fixture digests.

| Workflow run | Warm repeated ratio | Build-inclusive ratio | One-off ratio |
| --- | ---: | ---: | ---: |
| [#49369967612](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369967612) | 1.0472× | 1.0478× | **0.6205× regression** |
| [#49369981815](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369981815) | 1.1026× | 1.0817× | **0.6539× regression** |
| [#49370192011](https://github.com/Hugloss/tokenizer-engine/actions/runs/49370192011) | 1.1221× | 1.0975× | **0.6802× regression** |
| [#49370201949](https://github.com/Hugloss/tokenizer-engine/actions/runs/49370201949) | 1.0741× | 1.0348× | **0.6195× regression** |
| [#49370245688](https://github.com/Hugloss/tokenizer-engine/actions/runs/49370245688) | 1.0912× | 1.0783× | **0.6710× regression** |

Across all **seven completed, unpooled executions** (378 raw observations),
warm ratios exceeded 1.05× in **5/7** runs and build-inclusive ratios in
**3/7**. The precommitted **primary build-inclusive** run failed that gate,
and the first independent replication also failed. All **7/7 one-off**
controls regressed. This does **not** justify default or automatic admission.
These repeats were *incidental*, not a prespecified seven-run statistical
design. The workflow was subsequently changed to audit archived evidence
without executing additional timing trials.

## Interpretation and limitations

Compiled sets remove eight repeated tuple-to-set conversions per pair,
and the public instances expose all four derived, immutable hashed sets.
However, Python membership counting has overhead, and the net measured
warm gain was small and variable. Across both runs, neither
build-inclusive ratio passed the precommitted 1.05× threshold.
Both one-off controls were substantially slower. Thus this experiment
supports only *selective, manually measured use* by high-reuse consumers;
it does not establish a general profitable construction threshold or
production speedup.

Absolute timings differed between the two runs despite unchanged source
and the same two-core affinity. Do not compare raw medians across the two
runs as if they were a matched timing pair. The ratio within each original
paired run is the reported metric. No heap/GC pressure or large natural
corpus analysis was measured. One source mention may appear in many
pairs; this is deliberately not independent one-shot work.

An initial exact-checkout run
[#49369562211](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369562211)
**failed** solely because a test patched `builtins.set` and thereby
interfered with `unittest.mock` itself. That run completed **no timing
observations**. The test was corrected to patch only the experimental
module; both later complete runs passed the original WSD tests and
all six new API tests. The failure remains recorded, not silently deleted.

These are deliberately authored Swedish-like sentences, **not real Swedish
morphology or semantic accuracy**. WSD006's separately studied real
Swedish paired accuracy remains a distinct non-significant result.
No generative/token-level loss, causal decoding, SentencePiece benefit,
compound segmentation quality, or vLLM performance was measured.

## Public consumer guidance

[Source-bound compiled set API](../../docs/CONTEXT_SET_REUSE.md).
Ordinary `compare_prepared_contexts` remains unchanged and is recommended
for one-off comparisons. No implicit caching or prediction behavior is
introduced. The experimental path is only appropriate when the same
source mentions are compared repeatedly and *a representative
application-level benchmark* establishes that its build cost is repaid.
