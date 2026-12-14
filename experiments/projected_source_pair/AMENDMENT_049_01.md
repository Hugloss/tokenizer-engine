# EXP049 — Post-measurement arithmetic erratum (no protocol changes)

The original [frozen protocol](PROTOCOL_049.md), committed at
`2fb709389ce3a76fa8eec8466ed1b8e4a22025ec`,
stated **162 observations across both seeds** for the three source
families, three scenarios, nine paired timing rounds and two arms
per independent hash-seed job.

That sentence has an **arithmetic mistake**, now explicitly corrected:
**2 hash seeds × 3 cohorts × 3 scenarios × 2 arms × 9 rounds =
324 individual original nanosecond timing observations**, or
**162 per original seed job**. The precommitted fixture, nine workload
cells, repeated comparison counts, two hash seeds, two CPU cores,
full-vector correctness controls and **>1.05× cold-256 gate across all
six cohort×seed combinations** did *not* change.

Both complete original jobs and all 324 raw values were archived
losslessly in [RECEIPTS_049.json](RECEIPTS_049.json). The original
protocol and its arithmetic mistake remain in Git and are not rewritten.
No results were selected after timing, no threshold adjusted and no
qualifying result was achieved. This is post-measurement disclosure,
not a new experiment.
