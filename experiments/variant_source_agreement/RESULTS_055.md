# EXP055 — Typed evidence source support and agreement trade-off

**Completed authored, rule-co-designed diagnostic, not independent gold.**
[Protocol](PROTOCOL_055.md), [complete row receipt](receipt_055.json),
[verification](VERIFICATION_055.json). Two fresh disjoint typed-token
activity/parts cohorts each use 10 TRAIN documents and 20 evaluation queries;
TRAIN vocabularies have 26 and 30 typed terms respectively. No real class labels
or automatic tokenization; no fitted label model. Unchanged EXP054 ungated
scores compared with two experiment-only abstention policies.

## Activity (20 queries, 13 answerable, 7 ambiguous/negative)

| Metric | Ungated | Exact-source agreement | All-source agreement |
|---|---:|---:|---:|
| Overall correct incl. abstention | 16/20 | 16/20 | **18/20** |
| Answerable correct | **13/13** | 12/13 | 11/13 |
| Correct abstention | 3/7 | 4/7 | **7/7** |
| Exact conflict | 0/1 | 1/1 | 1/1 |
| Weak-exact conflict | 0/2 | 0/2 | 2/2 |
| Weak-weak conflict | 0/1 | 0/1 | 1/1 |
| Ambiguous alternatives with supporting context | 2/2 | 2/2 | 2/2 |
| Answerable noisy descriptions | **2/2** | 1/2 | 0/2 |
| Corrections / regressions vs ungated | — | 1 / 1 | 4 / 2 |

## Parts (20 queries, 11 answerable, 9 ambiguous/negative)

| Metric | Ungated | Exact-source agreement | All-source agreement |
|---|---:|---:|---:|
| Overall correct incl. abstention | 17/20 | 17/20 | **18/20** |
| Answerable correct | **11/11** | 10/11 | 9/11 |
| Correct abstention | 6/9 | 7/9 | **9/9** |
| Exact conflict | 0/1 | 1/1 | 1/1 |
| Weak-exact conflict | 0/2 | 0/2 | 2/2 |
| Weak-weak conflict | 1/1 | 1/1 | 1/1 |
| Exact identifier probes | 3/3 | 3/3 | 3/3 |
| Answerable noisy descriptions | **2/2** | 1/2 | 0/2 |
| Corrections / regressions vs ungated | — | 1 / 1 | 3 / 2 |

## Negative evidence and limits

All-source agreement adds genuine conflict detection on this authored
challenge: each uncertain lexical source contributes a UNION of alternative
target document supports, not one vote per alternative. Exact-only agreement
fails weak-exact contradictions. The all-source guard abstains on every
ambiguous/negative probe in both domains, but rejects four clearly annotated
noisy answerable cases (A-E16, A-E17, P-E15, P-E16). Example: filter description
with negated valve mention; exact word overlaps do not interpret negation.
Context variant, no-context variant, exact-homophone and identifier cases
remain correctly handled. All-source agreement is not a default policy or
proof of calibrated precision; lexical sources are distinct token forms,
not guaranteed statistically independent evidence. The 40 cases are
intentionally written to stress this guarantee/trade-off; do not tune the
guard on them or claim real-world improvement. Neither policy changes the
baseline class scores; each can only retain a winner or abstain.

No real SNI codes, supplier catalog, semantic gold, raw publisher data,
private description, or timing evidence. The reusable module exposes
immutable document postings, per-source alternative target evidence, and
omission reasons only; class support and guard logic remain in experiment.

## Observed replay

Source subset from exact remote Git blobs at `85aa3ad83546a94260f070249796fbefcb92103d`,
Python 3.12.16, affinity CPUs 0/1, two numerical threads. 8/8 focused,
10/10 EXP054, 9/9 EXP053, 8/8 EXP052, 16/16 EXP051 tests passed under both
hash seeds 0 and 123, with identical compact receipt bytes. Full package and
optional neural suites not run. No hosted CI.

Replay: `PYTHONPATH=src PYTHONHASHSEED=0 taskset -c 0,1 python experiments/variant_source_agreement/benchmark.py /tmp/exp055.json`.

Archive checks passed: 5/5 replay and mutation checks, 54/54 ledger and
14/14 planner tests. EXP051–054 source and receipt auditors passed; five
studies discoverable without evidence gaps on the partial file subset.
