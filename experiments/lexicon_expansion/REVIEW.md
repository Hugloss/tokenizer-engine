# D2/D3 follow-up criteria

Preserve the original per-query means, including the original convention
that an empty denominator scores one. Also report micro precision and recall
on additions alone and the fraction of negative queries that gained any
term. Require zero false expansions on a separate authored pair audit.
Use expected targets written separately from ingestion. Include an
abbreviation, an absent assertion, a reverse direction, a wrong context,
and an unrelated edge. Do not select thresholds on these queries.

On the original two negative queries, selective expansion added nothing.
The unconditional baseline expanded one. The supplementary pair audit
covers six of eight asserted directions. All four eligible pairs were
returned and none of the four ineligible pairs were returned. These
authored checks do not estimate real lexical coverage.
