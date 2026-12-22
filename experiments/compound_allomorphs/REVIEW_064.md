# EXP064 post-review

The historical results and summary at `5d1dfe7` describe generator v1.
Simplex negatives were sampled with replacement. Rejected draws reduced
negative support, and compounds were checked against training compounds
only. Treat negative rates as rates over sampled rows. For example, seed
1 passed directly to `generate(1, 500, version=1)` yields 4,489 rows and
4,245 distinct surfaces. The EXP065 and EXP066 scripts keep this sampling
for comparability. Use the original commit for exact historical replay.

One negative result deserves emphasis. At 20,000 stems A4 alone averaged
1.0 gains and 2.6 losses per replicate versus A0 in the archived summary.
The cumulative A5 gain does not imply a gain for each family.

Generator v2 rejects withheld stems as training surfaces, excludes all
lexicon entries from test compounds, and resamples until test surfaces are
distinct and cohort sizes are met. Known simplex negatives may still be
inventory entries. Rejection changes the realized mixture, especially
when few distinct known stems are available. The runner defaults to
`receipt_064_v2.jsonl`. Use `--version 1 --receipt PATH` for the old
sampling and `analyze_exp064.py --receipt PATH` for either version.
Keep the versions separate. No replacement sweep is claimed here.
