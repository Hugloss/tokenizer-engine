# Predicted component diagnostic

Two independent JavaScript reproductions were executed: boundary scanning with component substitution, then exhaustive vocabulary-pair enumeration with offset splicing. Both agreed on the base cohort. The second also evaluated vocabulary ablations. The committed Python module and its assertions have not been executed.

| Vocabulary | Hits / 5 | Changed candidates | Negative inputs / 5 |
|---|---:|---:|---:|
| Authored base | 5 | 7 | 1 |
| Add lön and kopp | 5 | 9 | 3 |
| Remove lif from base | 3 | 4 | 1 |
| Empty | 0 | 0 | 0 |

Base vocabulary misses chefslön and kaffekopp because their heads are absent. Adding those heads restores chevslön and kafekopp errors. Thus the apparent precision gain 5/9 to 5/7 is a coverage confound, not improved semantic discrimination. Qvistberg→kvistberg remains a name-preservation failure. Removing lif loses lifstid and lifskraft. Empty vocabulary abstains on everything. All vocabularies and examples are authored with evaluation knowledge; no independent segmentation or semantic accuracy claim. Next measure partition coverage separately and compare against an independently frozen vocabulary and unknown fallback.
