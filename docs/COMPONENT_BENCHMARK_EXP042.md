# EXP042 — Compact full-context feature reuse without repeated token tuples

**Category:** exact synthetic contextual-feature preparation **and
nine-feature pair comparison**, 128 annotated mentions sharing one
already parsed source. Not an accuracy, generative tokenizer, or
end-to-end document parsing benchmark.

| Condition, EXP037/EXP036 baseline vs EXP042 | Hash seed 0 | Hash seed 123 |
| --- | ---: | ---: |
| 128 warm mention preparations + 256 full-nine-vector comparisons | **3.5110×** | **3.3675×** |
| 128 cold mention preparations, source compilation included + 256 comparisons | **2.9446×** | **2.8200×** |
| One cold unique mention + self comparison | **0.9219× regression** | **0.9165× regression** |

Original two-core Python 3.11.18 jobs, nine alternating paired rounds
per scenario/seed, **108 official raw timing observations** and **512
exact nine-feature parity comparisons per seed**. The precommitted
cold batch >1.05× acceptance gate passed both runs. Complete source
SHA, fixture SHA and timed-checkout identity pinned in
[protocol](../experiments/compact_context/PROTOCOL_042.md),
[results](../experiments/compact_context/RESULTS_042.md),
[official receipts](../experiments/compact_context/RECEIPTS_042.json),
[independent auditor](../experiments/compact_context/audit.py)
and [consumer guide](COMPACT_CONTEXT_REUSE.md).

Five complete **unplanned pre-renumber** paired runs (540 additional
original timing observations, all original negative controls) are
[retained separately](../experiments/compact_context/PRE_RENUMBER_042.json)
and never silently pooled with the official gate. Originally labeled
EXP039, this study was renamed EXP042 to avoid concurrent unrelated
EXP039 source collisions (PRs #56 and #57); exact old source hashes
are retained. **No default implementation or automatic cache change**,
and no measured total memory or trained model inference gains.
