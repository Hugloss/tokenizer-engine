# Closure decision — #189

**Research qualification complete; production promotion rejected.**
The issue's completion criterion is a fresh independent reference receipt,
meaningful negative/identity controls, and an explicit reviewed decision,
not a forced production promotion after a negative experiment.

## Independent identity control extension

The initial Lexin compound-linked-entry cohort had no eligible confusable
pairs, so a separate, operator-approved citation-only scope was registered
in data-index #527. Exact same dated Lexin XML, separate native receipt
scope: citation form, grammatical category and editorial article/lemma/
variant identities only. No definitions, inflections, example text for
pair labeling, model training, row publication or semantic-equivalence
judgments.

The final source-only freeze `identity_freeze.json` excluded the primary
morphology graph, all known prior authored and historic lexical exposure,
and previous CompoundPiece, EMEA and Lexin compound target/constituent
inventories (53,822 exposure tokens). 4,346 unique citation records
survived; the deterministic model-blind selector retained 818 disjoint
editorial identity pairs, including 152 true edit-one and 666 shared-prefix
pairs. Same source category, different article/lemma/variant IDs; excluded
marked variants and ambiguous citation spellings. Independent source
identity does not prove semantic dissimilarity. Linked Lexin compound
controls had zero pairs and remain accurately recorded, not overwritten.
Pre-inference registration: tokenizer-engine PR #190 comment 8232438702,
producer 5c42d82e, index 9c936a2c; scope-specific original receipt bound.

| Pair stratum | Total | Bounded resolved | Productive resolved | Bounded false merges | Productive false merges |
|---|---:|---:|---:|---:|---:|
| All | 818 | 586 | 643 | 1 | 1 |
| Edit one | 152 | 72 | 81 | 1 | 1 |
| Shared prefix | 666 | 514 | 562 | 0 | 0 |
| Both citation known | 482 | 482 | 482 | 0 | 0 |
| At least one citation unknown | 336 | 104 | 161 | 1 | 1 |

Productive resolved coverage 78.61% vs 71.64%, with one observed false
merge in each arm (one-edit, at least one citation unknown). Conditional
false-merge rate 1/643 vs 1/586; no zero-error claim. Unknown or ambiguous
analyses do not constitute correct distinct-lexeme decisions. The minimum
support and coverage gates pass; zero false mergers gate fails.
`identity_score.json` stores all denominators and conditional rates.
`identity_review.json` audits source commitment, group partitions and
rate/gate arithmetic without inference. The source-only
`lexin_identity_replay_20261230.py` adapter reconstructs the frozen
identity cohort without re-scoring it under original private approvals.

## Milestone disposition

1. **M1 complete:** three authorized source scopes in data-index (#520,
   #522, #527); native data-acquisition verification and scope receipts.
   CompoundPiece automatic labels/shared ancestry, independent editorial
   Lexin markings and author-annotated EMEA are not conflated.
2. **M2 complete:** fresh publisher/author-labelled boundary controls and
   explicit EMEA negative controls, strict constituent-novel subset, plus
   818 independently edited source-entry identity pairs. Multiple support
   thresholds and limitations documented; no rows published. All
   comparisons committed before inference.
3. **M3 complete:** 9 unique fixed development arms over the two
   iterations. Guarded conservative candidate improves exact boundaries
   on CompoundPiece and Lexin, lowers derivation development splits and
   EMEA false splits. Negative allomorph development arms, EMEA positive
   regression and one observed morphology false merge preserved.
   No tuning on consumed #188 or any new validation cohort.
4. **M4 complete, no promotion:** two independent receipt-only arithmetic
   audits plus source-only freeze reconstructions and local tests. EMEA
   positive denominator 28 is below 100 minimum and exact/recognized
   coverage regresses. Lexical identity pair zero-false-merge gate also
   fails. Do not change production defaults or represent the opt-in
   research profile as qualified. Future development must use new
   development inputs and genuinely new frozen controls; the consumed
   validation sets cannot select additional rules.

No new production code path, package dependency, training, or hosted
Actions introduced. Existing byte-acquisition infrastructure was used,
so no redundant data-acquisition implementation/PR was needed. No
copyrighted dictionary entries, example rows, private identity maps or
predictions are in Git.

Receipt-only verification, without access to any publisher materials:

```bash
PYTHONPATH=src:. taskset -c 0,1 python -m experiments.verify_compound_qualification experiments/compound_qualification_20261230
PYTHONPATH=src:. taskset -c 0,1 python -m experiments.verify_lexin_identity_receipts experiments/compound_qualification_20261230
```

Source-only replay adapters are parameterized; use exact private manifests,
originals, canonical index snapshots and approvals. Do not run inference
again on the consumed cohorts. Separate review means independent
arithmetic and commitment reconstruction, not separate expert human
reannotation or independent third-party code sign-off.
