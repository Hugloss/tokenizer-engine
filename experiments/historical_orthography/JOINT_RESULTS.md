# Joint modern-lexicon compound diagnostic

Executed two JavaScript reproductions: forward edit generation and independent inverse vocabulary-pair enumeration. Both agreed on the base cohort. The committed Python module and its assertions were not executed.

| Configuration | Hits / 6 | Changed candidates | Negative inputs / 7 |
|---|---:|---:|---:|
| One changed component | 5 | 6 | 1 |
| Two changed components | 6 | 7 | 1 |
| Remove liv | 3 | 4 | 1 |
| Empty vocabulary | 0 | 0 | 0 |
| Add distractor entries chev and kafe | 6 | 9 | 3 |

The added authored compound lifbref requires two changed components. Qvistberg→kvistberg persists as an identity-preservation failure. Distractor entries restore chefslön→chevslön and kaffekopp→kafekopp; these entries are deliberate noise probes, not claims of valid Swedish lexemes. The modern vocabulary excludes historical target components but was authored with evaluation knowledge. No independent corpus or semantic improvement claim. Maximum counts changed components, not arbitrary edit operations. Two components only; no full repository regression run. Preserve failures and evaluate independent vocabulary, protected names and contextual ranking next.
