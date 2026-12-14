# Qualified default UTF-8 coordinate constructor — final verification

**Change:** Only `ContextDocument.from_text`'s codepoint-to-byte
offset loop; all validated original public semantics and other source
code remain intact. Historical EXP040/EXP047 benchmark implementations,
fixtures, results and receipts are unchanged.

## Independent qualification

[Original merged EXP040 performance study](../experiments/ordinal_utf8_offsets/RESULTS_040.md)
and [EXP047 short-to-long no-regression study](../experiments/source_offset_crossover/RESULTS_047.md)
are separately source-pinned to their **unmodified old defaults**.
Their original 144 and 288 complete timing samples are never silently
relabelled as performance measurements of this production patch.

[**Exact production checkout run #49387938948 — SUCCESS**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49387938948),
commit `728cb624db68debde64b84f47241357686c4a201`,
CPython 3.11.18, independent hash seeds 0/123.

| Verification family | Per seed |
| --- | ---: |
| New independent original-encoding constructor reference | 6/6 |
| Historical EXP040/047 Unicode/source controls | 8/8 |
| Independent EXP040/047 unchanged-original receipt audits | 16/16 |
| Existing contextual source compatibility | 49/49 |
| Merged lexical source + authored context challenge | 14/14 |
| **Package tests** | **93/93** |
| Curated research inventory | **53 reviewed** |

**186/186 focused test executions passed across both seeds.**
The new reference constructor uses the original
`len(char.encode('utf-8'))` formula, not the experimental
`ord(char)` algorithm, and verifies all document fields plus
original error behavior. The changed production source is compared
against independently constructed expected offsets and indexes for
all eight EXP047 source classes, Unicode width boundaries, 128
reproducible mixed-valid-Unicode inputs, repeated Swedish mentions,
invalid surrogate scalars and non-string values.

## Cleanup and limits

The temporary two-seed workflow is removed from this PR after
the successful exact-checkout run. Documentation and workflow deletion
are administrative post-verification commits, not a new experiment
or an additional performance qualification. No recurring Actions
workflow is added.

These tests establish output/source-coordinate correctness and
compatibility on this checkout. Report only the separately measured
synthetic Python 3.11 two-core source-constructor performance from
EXP040/047; do **not** claim new held-out real Swedish WSD,
compound segmentation, tokenizer-model quality, memory improvements
or language-model inference throughput.

## Combined-main reconciliation after EXP046 / EXP048

After the initial successful production checkout, independent PRs for
EXP046 incremental rank-key reuse and EXP048 source-pair crossover
merged to `main`. Git-tree reconciliation combined the latest full
mainline tree with only this PR's four production/doc/test changes;
no concurrent tokenizer implementation was replaced. The original
production source patch blob remains `2180a655ffcd4db8e1c8225290148e6bee80ce4d`.

[**Exact combined-main two-seed run #49388369600 — SUCCESS**](https://github.com/Hugloss/tokenizer-engine/actions/runs/49388369600),
source `a35df9f6614981dc76e70681b956bdae8501fde5`,
CPython 3.11.18, independent hashseeds 0 and 123:

| Original/merged regression family | Tests per seed |
| --- | ---: |
| Independent original constructor encoder | 6/6 |
| Historical EXP040/EXP047 source tests | 8/8 |
| Independent original EXP040/EXP047 receipt auditors | 16/16 |
| Existing contextual regressions | 49/49 |
| Lexical-source and authored challenge tests | 14/14 |
| Concurrent merged EXP046 ranking regression tests | 10/10 |
| **Total package test executions** | **103/103** |
| Curated source-derived research inventory | **55 studies, all reviewed** |

**206/206** combined-main package test executions passed across the
two independent hashseed jobs. An initial integrated run
[#49388247154](https://github.com/Hugloss/tokenizer-engine/actions/runs/49388247154)
passed all focused tests but failed the inventory gate because the
just-merged EXP048 study had no curated review entry. The added review
is grounded in its original receipts and explicitly preserves the
**one-cold-pair regressions** and unqualified small-source N=2
results. No original EXP048 source/receipt/timing value was changed.

The temporary combined-main workflow was removed after this success.
The verification document update and workflow removal are strictly
administrative; no new timed performance numbers are claimed.
