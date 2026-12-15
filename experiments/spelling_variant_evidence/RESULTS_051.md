# EXP051 — Guarded spelling-variant candidate evidence results

**Status:** completed first-party authored diagnostic; useful retrieval evidence
with mandatory abstention for unreviewed fuzzy identities. No model promotion.
[Protocol](PROTOCOL_051.md), [complete row receipt](receipt_051.json),
[source and local replay verification](VERIFICATION_051.json).

## Same 69-case comparison

52 canonical vocabulary forms; five invented reviewed alias pairs.
All rows are authored for this diagnostic; the 18 transfer rows are different
word forms from the user examples, **not an independent blinded gold set**.
No case labels are used by lookup. Candidate hit@1 and hit@3 both equal the
reported counts below because intended positives were ranked first.

| Cohort / metric | NFC + casefold exact | Unsafe first candidate | Guarded |
|---|---:|---:|---:|
| User variants retrieved | 0/3 | 3/3 | 3/3 |
| Additional authored variants retrieved | 0/18 | 18/18 | 18/18 |
| Unsupported variant retrieval | 0/5 | 0/5 | 0/5 |
| All unreviewed variants retrieved | 0/26 | 21/26 | 21/26 |
| Exact / normalized identity retained | 28/28 | 28/28 | 28/28 |
| Exact homophone/near-homophone controls retained | 12/12 | 12/12 | 12/12 |
| Negative/ambiguous inputs with candidates | 1/13 | 4/13 | 4/13 |
| False accepted negative/ambiguous matches | 0/13 | 4/13 | 0/13 |
| Invented reviewed aliases accepted correctly | 0/2 | 2/2 | 2/2 |
| Overall positive candidate retrieval | 28/56 | 51/56 | 51/56 |
| Overall trust-policy agreement | 67/69 | 44/69 | 69/69 |
| Selected/trusted lexical form coverage | 28/69 | 55/69 | 30/69 |

The trust-policy metric uses the deliberately frozen conservative contract;
69/69 agreement is not a real-world semantic accuracy estimate. The guarded
method never accepts an unreviewed heuristic as fact. The unsafe baseline
accepts all 21 retrievable unreviewed variants and four negative/ambiguous
rows. Matching sounding words or overlapping aliases is not legal entity
resolution.

## User examples

- Öhrnar → Örnar: vowel + hr candidate evidence.
- Vexthuset → Växthuset: weak e/ä key evidence.
- W3xthuset → Växthuset: interior 3→e, w→v, weak e/ä evidence.
- When all three spellings exist separately in the vocabulary, original exact
  forms remain first and trusted. No entity merging is inferred.

## Preserved negative findings

The five misses are afdelning, vaexthuset, oernar, ornar and roer. We do not
retrofit the original frozen rules to these evaluation queries. New transliteration,
historical spelling and missing-diacritic experiments require a new protocol
and fresh evaluation forms. Identity controls are deliberately limited, and
some word-like technical identifiers can still generate false fuzzy proposals.
This is not a pronunciation dictionary, broader typo-distance baseline,
contextual disambiguation study, real Swedish source validation, SNI/parts
classifier result, or throughput benchmark.

## Observed local verification

- Exact Git-blob verified subset at `a5216792b778168d3a7259863f49b0b21fddd4e5`;
  not a full checkout; Python 3.12.16, affinity CPUs 0/1, two numerical threads.
- 16/16 focused tests each at PYTHONHASHSEED=0 and 123; receipt JSON bytes equal.
- Existing UTF-8 5/5, sense-fusion 9/9, word-commonness 8/8 tests passed.
- Full package/optional neural suite not run; no hosted CI or real publisher data.

Replay with `PYTHONPATH=src PYTHONHASHSEED=0 taskset -c 0,1 python experiments/spelling_variant_evidence/benchmark.py /tmp/exp051.json`; compare the resulting JSON bytes to the committed receipt.

Archive verification: receipt replay and corruption checks 5/5, research ledger
54/54 and verification-planner 14/14 unit tests passed. The new study is
discoverable with no evidence gaps on the local subset. Full repository
inventory was not run on this partial checkout.
