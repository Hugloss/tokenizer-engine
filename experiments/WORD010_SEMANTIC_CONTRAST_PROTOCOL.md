# WORD010–012: semantic contrast protocol

The original preregistration below predates the authored diagnostics.
The SEM001–004 labels in this study are local to WORD010. See the
[challenge results](RESULTS_SEM001_CHALLENGE.md) and
[diagnostic ledger](RESULTS_SEM004.md). Keep them separate from the
sentence inference experiments.

Scorer revision 2 requires JSON Booleans for the insufficient-evidence flag.
The original development and challenge cases use the same scoring targets.

## Hypotheses
Activity-object evidence distinguishes descriptions sharing nouns but differing in activity. Compound heads distinguish component type from application. Predicate-local negation reduces unsupported positive evidence without suppressing unrelated affirmative predicates.

## Authored development contrasts (not private originals)
| Text | Expected evidence |
|---|---|
| Bolaget erbjuder | incomplete |
| Bolaget tillverkar målarfärg | tillverka / målarfärg |
| Bolaget säljer målarfärg | sälja / målarfärg |
| Bolaget hyr ut målerimaskiner | hyra ut / målerimaskiner |
| Bolaget reparerar målerimaskiner | reparera / målerimaskiner |
| Bolaget målar inte men säljer färg | måla negated; sälja affirmative |
| Bolaget planerar att sälja färg | planned, not asserted current activity |
| Drivaxellager | lager |
| Drivaxeltätning | tätning |
| Drivaxelskydd | skydd |
| Motoroljepumpspackning | packning |
| Reservdel till maskin | generic, insufficient family evidence |

## Comparisons
Freeze word/character baselines, then add predicate-object, compound-head and scoped polarity features separately and jointly. Compare learned fusion against fixed weighting. Preserve original text and offsets; unknown analysis is distinct from negative polarity. No class codes in tokenizer APIs.

## Data and verification
For the UD Swedish Talbanken candidate, resolve the edition and permitted uses through `data-index`. UD uses obj, compound:prt, nsubj:pass and advmod with Polarity=Neg; these are syntactic evidence, not guaranteed semantic truth. No external corpus is bundled here.

Group splits by source and authored template family; freeze TRAIN/DEV/TEST before fitting. Keep original private data outside public repository. Report exact tuple accuracy, head accuracy, scope accuracy, macro-F1 and paired accuracy at matched coverage separately by domain. Keep unknown cohorts separate. Use two CPU cores and seeds 0,1,43 for learned comparisons; no heavy hosted runs. Retain failures and abstentions. Do not promote production models based on authored examples. Full implementation and native verification remain pending.
