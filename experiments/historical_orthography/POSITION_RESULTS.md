# Position-aware edit diagnostic

Executed position_rules.py locally twice (default and PYTHONHASHSEED=2), using a local fixture-only copy of TRAIN, TEST, NEG from learned_rules.py. Six assertions passed per execution; identical printed results. Full repository suite not run.

| Method | Hits / 7 | Candidates | False inputs / 15 |
|---|---:|---:|---:|
| Unrestricted | 6 | 25 | 13 |
| Position-aware | 6 | 6 | 0 |

Independent reproduction of previous sequence and span algorithms confirmed 5/16 and 6/17 correct/total candidates on the original cohort, and 6/25 for span on the extended cohort.

Fresh authored post-review probes (position-aware, executed):
- Modern Swedish kaffe→kafe, chef→chev, under→unter, sida→sita, medel→metel.
- Name-preservation probes haakon→håkon, saarinen→sårinen (nb), qvist→kvist (sv).
- qvinnor→kvinnor succeeds; lifstid→listid misses intended livstid; aaret yields no candidate (intended året).

All eight preservation probes generated changed candidates. Name probes assume identity preservation, not that alternate spellings are universally wrong. Two of three additional positive probes fail. These probes are authored after inspecting the rules, not a random corpus or independent accuracy estimate. No production or semantic improvement claim. Boundary conditioning can also block productive compound-internal changes. Preserve failures and investigate component-relative boundaries and independently sourced lexicons.
