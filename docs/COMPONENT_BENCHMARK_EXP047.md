# EXP047 — Full UTF-8 constructor crossover: tiny to long texts

**Component:** complete `ContextDocument.from_text` construction (strict
source validation, SHA, word spans, every Unicode byte offset and original
mapping indexes). **Original default remains unchanged in EXP047**.
This compares the frozen original constructor with the separately
implemented, experimental EXP040 ordinal-width constructor.

| Original authored complete-source class | Seed 0 old/new | Seed 123 old/new | Required original/new |
| --- | ---: | ---: | --- |
| Empty | **1.0177×** | **1.0014×** | >=0.97× |
| Single ASCII word | **1.0070×** | **1.0177×** | >=0.97× |
| Short Swedish | **1.0745×** | **1.0685×** | >=0.97× |
| Short multibyte | **1.0680×** | **1.0741×** | >=0.97× |
| Medium ASCII | **1.1262×** | **1.1023×** | >=1.00× |
| Medium Unicode | **1.1244×** | **1.1355×** | >=1.00× |
| Long ASCII | **1.1167×** | **1.1143×** | >1.05× |
| Long Unicode | **1.1239×** | **1.1004×** | >1.05× |

**Frozen acceptance: 16/16 cells passed** in the first completed
original run. Sixteen checks compare nine alternating two-arm timing
rounds each, with repeated full-source constructor calls to avoid
underresolved empty/single-word timers. **288 original nanosecond
observations** retained. Python 3.11.18, two pinned CPU cores, independent
hashseeds 0/123, 8 newly authored fictional sources.

[Protocol](../experiments/source_offset_crossover/PROTOCOL_047.md) ·
[Result and initial failed test-control note](../experiments/source_offset_crossover/RESULTS_047.md) ·
[Original source-pinned receipts](../experiments/source_offset_crossover/receipt_047.json) ·
[Independent audit](../experiments/source_offset_crossover/audit.py) ·
[First complete run #49386109693](https://github.com/Hugloss/tokenizer-engine/actions/runs/49386109693).

**Crucial limits:** this is a repeated constructor microbenchmark
on the same source, not a genuine cold-new-input sequence, not a matched
peak-memory study and not corpus-level real Swedish disambiguation.
An empty-document ratio near **1.0014×** is effectively neutral; do
not promote a claim that every short document is significantly faster.
No observed 3% short regression in this specific trial permits only
**separate reviewed production adoption**, after independent legacy
byte-reference tests and package-wide regression qualification.
