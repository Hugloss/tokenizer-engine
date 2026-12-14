# EXP038 — Validated UTF-8 raw bytes for ContextDocument coordinates

**Category:** full Python source document construction; **not
qualified for default change**. A separate preregistered source-only
experiment, not a component of EXP037 batch preparation, EXP036
pairwise Jaccard or tokenizer inference.

[Protocol](../experiments/utf8_offset_reuse/PROTOCOL_038.md),
[full results](../experiments/utf8_offset_reuse/RESULTS_038.md),
[all 216 exact-source timings](../experiments/utf8_offset_reuse/RECEIPTS_038.json)
and [independent corruption-controlled auditor](../experiments/utf8_offset_reuse/audit.py).

| Full constructor candidate C vs current default A | Hash seed 0 | Hash seed 123 |
| --- | ---: | ---: |
| ASCII source | 1.0847× | 1.0879× |
| Swedish source | 1.1048× | 1.1200× |
| Mixed source | 1.0948× | 1.0936× |
| **Multibyte-heavy** | **1.0417× — reject** | **1.0430× — reject** |

Nine rotated triplet timing rounds for each of 4 original Unicode
source classes, two independent hash seeds, 2 pinned cores, CPython
3.11.18, full original text/word/offset/index parity. The frozen
qualification demanded C/A >1.05× in **all 8** case×seed observations;
only 6/8 qualified. No default source-method change. Candidate B
(UTF-8 byte lead offsets but retaining redundant validation) also
failed the multibyte class. All original results retained, no
best-seed selection or posthoc threshold adjustment.
