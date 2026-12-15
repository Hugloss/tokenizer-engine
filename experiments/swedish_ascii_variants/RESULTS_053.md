# EXP053 — Missing-diacritic and ASCII digraph spelling evidence

**Completed first-party authored rule-coverage diagnostic.** EXP051/052 remain
unchanged. [Protocol](PROTOCOL_053.md), [complete row receipt](receipt_053.json),
[source verification](VERIFICATION_053.json).

Same 63 new authored rows and 38 vocabulary forms. The optional profile
composes existing spelling evidence with ASCII digraph and mark-loss keys, which
are weaker than earlier channels and can never authorize a trusted lexical form.

| Metric | EXP052 prior | EXP053 extended | Unsafe first |
|---|---:|---:|---:|
| Unreviewed variant hit@1/@3 | 0/31 | 26/31 | 26/31 |
| Digraph probes | 0/10 | 10/10 | 10/10 |
| Missing-mark probes | 0/9 | 9/9 | 9/9 |
| Composed spelling/ASCII probes | 0/6 | 6/6 | 6/6 |
| Unsupported probes | 0/5 | 0/5 | 0/5 |
| Original exact words and IDs preserved | 20/20 | 20/20 | 20/20 |
| Negative/ambiguous queries with candidate | 2/12 | 3/12 | 3/12 |
| Negative/ambiguous queries accepted | 0/12 | 0/12 | 3/12 |
| Overall positive hits | 20/51 | 46/51 | 46/51 |

Example candidate forms: traedgaard → Trädgård, rormokare → rörmokare,
waermevaexlare → värmeväxlare, qvarnfoeretag → kvarnföretag. Both source
and target edits are traced. Exact distinct words mala/måla and bara/bära
remain separate; unknown garda can propose gårda and gärda, but cannot select
one. Added candidate-bearing ambiguity 3/12 vs 2/12 is preserved.

Five unsupported rows remain: raeksmorgaas (mixed digraph and omission),
al, oel, haar (short source forms), cafe (other accent). No post hoc
modification of the rules or cohort. No historical f-before-d or interior
pronunciation rule, compound segmentation, semantic/entity resolution or
classification accuracy was measured. Candidate recall on designed cases
does not estimate broader name matching or production accuracy.

## Observed replay

Source subset from exact remote Git blobs at `d3ac33bc99c7de8ad73d5fe87bb928fa3dd44ebf`,
Python 3.12.16, affinity CPUs 0/1 and two numerical threads. 9/9 new tests,
8/8 EXP052 and 16/16 EXP051 tests passed under each hash seed 0/123. Receipt
bytes identical. No hosted CI or full repository/optional neural tests.

Replay: `PYTHONPATH=src PYTHONHASHSEED=0 taskset -c 0,1 python experiments/swedish_ascii_variants/benchmark.py /tmp/exp053.json`.

Archive checks passed: 5/5 replay and mutation checks, 54/54 research-ledger
and 14/14 verification-planner tests. Both original EXP051 and EXP052
source/receipt auditors pass. All three studies are discoverable without
evidence gaps on the file subset.
