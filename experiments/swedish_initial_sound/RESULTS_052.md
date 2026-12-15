# EXP052 — Swedish initial-sound candidate evidence

**Completed authored, rule-co-designed diagnostic**. Base EXP051 unchanged.
[Protocol](PROTOCOL_052.md), [complete row receipt](receipt_052.json),
[source verification](VERIFICATION_052.json).

Same 61 fresh authored cases and 46 vocabulary forms, comparing unchanged
EXP051 against its composition with a separate lower-priority initial j/sj/tj
sound hypothesis. Rule motivation: [Skolverket spelling teaching reference](https://larportalen.skolverket.se/api/resource/P03WCPLAR148724).
This is not a blinded source-disjoint evaluation or a pronunciation dictionary.

| Metric | EXP051 spelling | EXP052 combined | Unsafe choose first |
|---|---:|---:|---:|
| Unreviewed variant hit@1/@3 | 0/24 | 21/24 | 21/24 |
| In-scope prefix probes | 0/21 | 21/21 | 21/21 |
| Out-of-scope probes | 0/3 | 0/3 | 0/3 |
| Exact words / identifiers preserved | 23/23 | 23/23 | 23/23 |
| Negative/ambiguous queries with any candidate | 2/14 | 5/14 | 5/14 |
| Negative/ambiguous queries accepted | 0/14 | 0/14 | 5/14 |
| All positive candidate hits | 23/47 | 44/47 | 44/47 |

Example candidates: sjorta → skjorta, sjärnbild → stjärnbild, tjedja →
kedja, jissa → gissa. Separate real words such as gärna/hjärna, jäst/gäst,
kära/tjära and själ/skäl/stjäl retain their literal lexical identity. Unknown
schäl produces multiple alternatives without trusting any. The three
unchanged misses chorta, stasjon and garasch are preserved; the new channel
does not model ambiguous loans or interior sound patterns. More coverage
creates more ambiguous candidate evidence: 5/14 versus 2/14. Zero false
acceptances here reflects the strict no-fuzzy-trust policy, not measured
real-world precision.

The complete prior EXP051 spelling keys are composed unchanged. Existing byte
codec and compound/context APIs are unchanged. No general pronunciation,
entity linking, classification accuracy, model quality, or runtime speed
claim is made. SNI and spare-parts consumers need context-aware candidate
ranking and held-out real data before adopting this as a predictive feature.

## Observed replay

Exact Git-blob verified subset at `2f1f6bd9a59c17fd3c0f90fa079c02274e871516`;
Python 3.12.16, CPU affinity 0/1, two numerical threads. Each seed 0 and 123:
8/8 new and 16/16 EXP051 regression tests passed; the two JSON receipts were
byte-identical. Full package and optional Torch suites not run. No hosted CI.

Replay: `PYTHONPATH=src PYTHONHASHSEED=0 taskset -c 0,1 python experiments/swedish_initial_sound/benchmark.py /tmp/exp052.json`.

Archive checks passed: 5/5 replay and mutation tests, 54/54 ledger and
14/14 verification planner tests. EXP051's source/receipt auditor still passed;
both new study entries were found without evidence gaps on the file subset.
