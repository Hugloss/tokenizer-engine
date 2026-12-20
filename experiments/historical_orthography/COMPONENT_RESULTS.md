# Component-relative spelling diagnostic

Executed a standalone local reproduction of the committed position algorithm and component experiment twice, including one run restricted to two CPU cores and a second with PYTHONHASHSEED=2. Four explicit controls passed in each run. Both produced identical candidate lists and counts.

| Method | Hits / 5 | Candidates | Negative inputs / 5 |
|---|---:|---:|---:|
| Whole word | 1 | 10 | 4 |
| Oracle components | 5 | 9 | 3 |

Component candidates: lifstid→livstid; lifskraft→livskraft/lifskrat; hafsvatten→havsvatten; brefpapper→brevpapper; qvarnsten→kvarnsten. Negative candidates: chefslön→chevslön, kaffekopp→kafekopp, qvistberg→kvistberg. Preserve these errors.

Independent offset-splicing reproduction matched all five positive candidate sets. Boundary perturbation: lifs+tid loses livstid; lifs+kraft loses livskraft; lif+skraft retains livskraft but also lifskrat. Explicit linking-s segmentation is therefore useful but not sufficient.

All partitions and labels are authored, not independently discovered or authenticated. No automatic compound segmentation, learned semantic model or independent corpus qualification. Exact committed import chain and full package suite not executed. Next: compare predicted partitions and unknown fallback against oracle partitions, with name and modern-word controls.
