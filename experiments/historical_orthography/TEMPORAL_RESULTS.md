# Temporal metadata diagnostic

Executed JavaScript reproductions of the authored metadata scoring and a separate numeric bonus sweep. The committed Python module and assertions were not executed.

| Method | True positives / 4 | False positives / 4 | False negatives |
|---|---:|---:|---:|
| Always select | 4 | 4 | 0 |
| Date only | 2 | 2 | 2 |
| Context cue only | 3 | 0 | 1 |
| Context plus date | 3 | 0 | 1 |

The date bonus of one is mathematically inert at threshold two for cues -3, 0, 2. Bonus sweep 0,1,2,5 gives (TP,FP,FN) respectively (3,0,1), (3,0,1), (3,1,1), (4,2,0). Larger bonuses recover no safe incremental benefit on this cohort. Incorrect entity cue causes a false negative; date-only misses modern quotations and unknown dates. The year cutoff is an illustrative heuristic, not a historically validated reform date. Context cues and labels are supplied, not inferred. No actual text processing, neural training, independent corpus or full package regression execution. Preserve negative result; next use continuous learned evidence with independent dated text and distinguish document date from quoted passage date.
