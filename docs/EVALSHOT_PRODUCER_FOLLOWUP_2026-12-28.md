# Second public LING001 diagnostic, 2026-12-28

The source branch reported a second run on the same 24 public cases
in both option orders. EvalShot performed the scoring. This integration
preserves the reported aggregate results without publishing model or
operator identifiers, endpoint details, predictions or receipt metadata.
The model revision was not attested. No hosted inference or independent
rescoring was performed during integration.

| Reported metric | First run | Second run |
| --- | ---: | ---: |
| Paired exact | 18/24 | 19/24 |
| Semantic consistency | 23/24 | 23/24 |
| Answerable cases covered in both orders | 18/18 | 18/18 |
| Ambiguous cases with two correct abstentions | 3/6 | 2/6 |
| Unsafe ambiguous cases | 3 | 4 |

For the second run, paired exact was 75% for compound meaning, 75% for
figurative language and 87.5% for synonym sense. The one additional paired
success came with one additional unsafe ambiguous case. These non-blind
diagnostics cannot establish a tokenizer improvement or general Swedish
accuracy. See the [earlier report](EVALSHOT_PRODUCER_RUN_2026-12-28.md).

## Request settings

The second run used the same fixed prompt, one request per row,
temperature zero, a 120-second timeout, an explicit output budget of
512 tokens and low reasoning effort. The branch reported a truncated
probe without the effort option. Effort is a backend request, not an
enforced limit or an observed token count.

The producer supports `--reasoning-effort low|medium|high` separately
from `--disable-thinking`. With neither option, both fields stay out
of the request. The default output budget remains 16 tokens. Use
`--max-tokens` to select a value from 1 to 512. Private receipts
record the requested settings. A truncated answer fails the run.
Only pinned public inputs are eligible for the built-in transport.
