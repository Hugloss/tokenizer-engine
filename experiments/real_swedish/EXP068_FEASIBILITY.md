# EXP068 feasibility — historical exposure overlap

Reported 2026-12-27, without independent verification in this review (surface-hash counts only; no row content
inspected). Under `AMENDMENT_068.md`'s strict rule — reject the
entire attempt if any validation or test word occurs in the
prior-exposure inventory — the fresh confirmation cannot run
on the previously inspected CoDeRooMor lemgram view:

| Set | Surfaces |
| --- | ---: |
| Prior validation + test (`EXP063-surface-v1`) | 4,335 |
| Fresh validation + test (`EXP068-fresh-v1`) | 4,302 |
| Overlap (fresh validation + test already exposed) | 1,514 |
| Overlap in fresh test alone | 846 |

The observed overlap alone blocks the frozen split. Two 35% subsets
can in principle be disjoint, so the percentages alone do not prove
that overlap is inevitable. The previous validation and test sets also
omit other exposure from training and prior inspection.

Keep EXP068 blocked. Use the complete reviewed exposure inventory
and newly admitted evidence. Do not retry salts to obtain a pass.
