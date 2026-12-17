# Post-review: rule precision and vocabulary sensitivity

Recomputed the committed fixture using independent JavaScript candidate enumeration and a standalone Python reproduction of the expanded scoring. The committed Python test suite itself has not been executed.

| Scenario | Correct targets | All changed candidates | Ambiguous positive inputs | Negative inputs with candidates |
|---|---:|---:|---:|---:|
| Raw rules | 7 | 14 | 1 | 6 |
| Authored oracle lexicon | 7 | 7 | 0 | 0 |
| Remove modern source fara | 7 | 8 | 0 | 1 |
| Remove target gård | 6 | 6 | 0 | 0 |

Raw candidate precision is 7/14 across both cohorts, and 7/8 on positives alone. Missing a modern source allows fara → vara; missing a target prevents gaard → gård. The authored lexicon is not independent and cannot establish real-world accuracy. Preserve these failure modes. Next qualification requires a separately sourced vocabulary and contextual ambiguity controls.
