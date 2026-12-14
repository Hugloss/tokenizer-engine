# EXP031 — Unplanned source-identical benchmark replications

The temporary original EXP031 benchmark workflow remained active while
documentation and independent auditors were committed. It therefore
produced **six additional successful complete benchmark runs** without
any intentional change to the tested original/new adapter source files.
This was *not* planned statistical replication or independent corpus
selection; it was an avoidable temporary CI trigger. Both temporary
workflows have since been removed from the branch.

Rather than discard apparently favorable repetitions, every original
JSON timing receipt is preserved losslessly in [REPLAYS_031.json](REPLAYS_031.json).
[Independent replay auditor](audit_replays.py) pins each actual Git
source commit, verifies source SHA256s are unchanged from the first
run, audits all original timing triples/medians/cohort identities
and rejects incomplete or corrupted evidence.

## Source-equivalent repeated measurements

The original baseline [run #49332902449](https://github.com/Hugloss/tokenizer-engine/actions/runs/49332902449)
used source commit 80f6fa0bbc5d918367ca2ffabaf69417a494cefd.
All six further runs retained identical original and new-module
source SHA256s, identical authored case cohorts, and reported
the original preregistered guard as passing.

| Run | Sparse | Dense | Unicode | Unknown | Guard |
| --- | ---: | ---: | ---: | ---: | --- |
| [Original #49332902449](https://github.com/Hugloss/tokenizer-engine/actions/runs/49332902449) | 1.604× | 1.977× | 1.621× | 1.380× | PASS |
| [Replay #49333477234](https://github.com/Hugloss/tokenizer-engine/actions/runs/49333477234) | 1.612× | 1.968× | 1.607× | 1.377× | PASS |
| [Replay #49333552446](https://github.com/Hugloss/tokenizer-engine/actions/runs/49333552446) | 1.610× | 1.905× | 1.619× | 1.386× | PASS |
| [Replay #49333611397](https://github.com/Hugloss/tokenizer-engine/actions/runs/49333611397) | 1.736× | 1.980× | 1.635× | 1.388× | PASS |
| [Replay #49333739966](https://github.com/Hugloss/tokenizer-engine/actions/runs/49333739966) | 1.600× | 1.969× | 1.602× | 1.372× | PASS |
| [Replay #49333850224](https://github.com/Hugloss/tokenizer-engine/actions/runs/49333850224) | 1.583× | 2.000× | 1.629× | 1.375× | PASS |
| [Replay #49333906989](https://github.com/Hugloss/tokenizer-engine/actions/runs/49333906989) | 1.616× | 1.967× | 1.615× | 1.376× | PASS |

All results are complete two-pass/one-pass source-reuse component
timing ratios; the snapshot-only arm remains less functional and is
*not* compared as an equivalent input/response. The raw sample count
is **7 × 108 = 756 original individual timing observations** and
**7 × 440 = 3,080 exact public snapshot/slice equality checks**.
The callback contract in each run is 2n vs n for the same nonempty
word, verified by separate instrumentation, not by retiming a callback
wrapper.

**Scope:** The repeated timings provide evidence of consistency for
this *one fixed synthetic fixture and same code*. They do not prove
new data generalization, statistical independence, real Swedish
tokenizer quality, language-model loss, production inference
throughput or a universally beneficial cache. Repeated CI use was
not needed; retain the receipts and avoid automatic expensive runs.
