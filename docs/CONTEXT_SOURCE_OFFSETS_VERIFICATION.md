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
