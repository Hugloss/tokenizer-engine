# Root isolation v1

Authored diagnostics only, no publisher runs. Partition all rows by
reviewed root identity before building the training lexicon. Count mixed
rows separately and reject missing identities.
Reject cross-partition surfaces and roots, held-out roots or complete
held-out surfaces present in the lexicon, and any unexpected lexical entry.

For each compound score the top eight under the frozen arm. Count exact,
then absent constituent, recognized gold within the top eight but ranked
below first, gold recovered in the top eight only after relaxing the
unknown-score cutoff, or no gold in either top eight. This last category
does not establish that no path exists beyond rank eight. Check the
diagnostic categories independently with authored controls.

## Before any future real-data run

Freeze a distinct, approved cohort and its exposure inventory first.
Require at least 50 previously uninspected compounds, 50 simplex controls
and 50 derivations per validation and test group. Compare A5 against A0
with the same training lexicon. Report paired per-word exact differences
and percentile intervals (10,000 resamples, seed 167). Require a strictly
positive lower 95% bound and no more than one percentage point absolute
increase in false splits on either control group. Report unknown and
abstention rates separately. If support is insufficient, report the
comparison as unavailable. This design does not authorize or resume EXP063.

## Authored results

The 256 combinations gave 100 training rows, 138 mixed exclusions,
nine validation and nine test compounds. The two measured intersections
were zero. All 18 held-out failures lacked a constituent, as expected
for a dictionary built strictly from training roots. Separate controls
exercise each outcome including ranking and threshold losses. These
results leave the previous real-data failure counts unchanged.
