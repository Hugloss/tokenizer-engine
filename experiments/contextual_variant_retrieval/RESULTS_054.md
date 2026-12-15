# EXP054 — Train-only context-anchored variant retrieval

**Completed authored, rule-co-designed activity and spare-parts document
retrieval diagnostic, not real classification.** [Protocol](PROTOCOL_054.md),
[full compact row and per-document receipt](receipt_054.json),
[source verification](VERIFICATION_054.json).

The frozen fixture has 12 activity TRAIN documents (36 unique typed terms), 8
parts TRAIN documents (24 unique typed terms); 24 and 22 separate evaluation
queries respectively. Each domain fits its own vocabulary and DF using only
TRAIN, typed token sets are disjoint across source rows, and class labels
are used only in the probe's max-per-label aggregation. Token boundaries and
literal/word namespaces are author inputs, not learned or automatically parsed.
The same IDF, class pool, 0.5 weak weight, and unique positive top-score policy
were used for all arms. No probabilities or model were fitted.

## Activity (24 evaluation cases, 17 answerable, 7 abstention)

| Metric | Exact | Ungated variants | Contextual variants |
|---|---:|---:|---:|
| Exact decision including abstention | 14/24 (58.3%) | **22/24 (91.7%)** | 21/24 (87.5%) |
| Answerable top-1 | 8/17 | 16/17 | 15/17 |
| Answerable coverage | 8/17 | 16/17 | 15/17 |
| Macro top-1 | 56.9% | 94.4% | 90.3% |
| Correct abstention | 6/7 | 6/7 | 6/7 |
| Context-supported variants | 2/9 | 9/9 | 9/9 |
| Exact homophones | 4/4 | 4/4 | 4/4 |
| Ambiguous-sound controls | 3/3 | 3/3 | 3/3 |
| Corrections / regressions vs exact | — | 8 / 0 | 7 / 0 |

## Parts (22 evaluation cases, 14 answerable, 8 abstention)

| Metric | Exact | Ungated variants | Contextual variants |
|---|---:|---:|---:|
| Exact decision including abstention | 14/22 (63.6%) | **19/22 (86.4%)** | 18/22 (81.8%) |
| Answerable top-1 | 8/14 | 13/14 | 12/14 |
| Answerable coverage | 8/14 | 13/14 | 12/14 |
| Macro top-1 | 65.4% | 95.0% | 90.0% |
| Correct abstention | 6/8 | 6/8 | 6/8 |
| Context-supported variants | 0/4 | 4/4 | 4/4 |
| Exact identifier controls | 4/4 | 4/4 | 4/4 |
| Case mismatch, near miss, protected wordlike ID | 4/4 | 4/4 | 4/4 |
| Corrections / regressions vs exact | — | 5 / 0 | 4 / 0 |

## Interpretation and negative evidence

- The weak variant feature resolves deliberately tied exact contexts:
  W3xthuset + service, tradgard + service, waermevaexlare + reservdel,
  and daecklager/vaermepump + service. Existing exact homophones stay
  separate because known words never expand.
- **Contextual gating does not outperform ungated** on this designed
  challenge. Ungated correctly retrieves two unanchored answerable cases
  (A-E16 W3xthuset and P-E13 vaermepump), contextual abstains. Neither
  arm improves negative abstention compared with exact.
- All arms fail conflicting context A-E18 (W3xthuset/reparation → mechanical),
  P-E11 (kondensator/10MF → motor), P-E21 (vaermepump/kondensator → capacitor).
  This is important: exact protected identifiers are not automatic entity
  resolution or conflict detection. Both variant modes miss unsupported
  A-E17 stasjon/service and P-E14 pump/service. These failures are preserved;
  do not fit a policy to this test and claim independent accuracy.
- Candidate assignment is deterministic greedy; query source and vocabulary
  target counted at most once, no exact/weak double counting. Prepared
  queries and scores can be consumed without rescanning train vocabulary.
  No timing claims were made.

The per-document receipt includes every compared document score and variant
contribution; the compact document arrays use the declared document_fields
column order. No real SNI codes, supplier catalog, semantic gold, raw publisher
data, private labels, or production performance claims. Both modes remain
opt-in; the ungated advantage is provisional and contextual gating adds
no proven precision benefit here. Real independently held-out data must be
evaluated in the downstream classification consumer.

## Observed replay

Source subset from exact remote Git blobs at `22fb6707ac129a712f246cd3230b7e6eed840a75`,
Python 3.12.16, affinity CPUs 0/1, two numerical threads. 10/10 focused,
9/9 EXP053, 8/8 EXP052 and 16/16 EXP051 tests passed under both hash seeds
0 and 123, with identical compact receipt bytes. Full package and optional
neural suites not run. No hosted CI.

Replay: `PYTHONPATH=src PYTHONHASHSEED=0 taskset -c 0,1 python experiments/contextual_variant_retrieval/benchmark.py /tmp/exp054.json`.

Archive checks passed: 5/5 replay and mutation checks, 54/54 ledger and
14/14 planner tests. EXP051–053 source and receipt auditors passed; four
studies discoverable without evidence gaps on the partial file subset.
