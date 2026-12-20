# Learned single-span edits — executed diagnostic

Executed a local copy of learned_rules.py twice (default hash seed and PYTHONHASHSEED=2); all four assertions passed both times. Separate local per-word inspection produced the following candidates.

| Source | Candidates |
|---|---|
| hvilken | none |
| öfver | över, övver |
| qvarn | kvarn |
| rödt | none |
| bref | bre, brev |
| gaard | gård |
| haar | hår |
| aaron | åron |
| aalto | ålto |
| aachen | åchen |
| fara | ara, vara |
| fisk | isk, visk |
| fint | int, vint |
| baat | none |
| hus | none |

Five correct targets among seven positive candidates and nine negative candidates: overall precision 5/16, recall 5/7. Minimum support two yields no candidates. SequenceMatcher aligns hwad as hw→v, which fails hvilken; godt has multiple edits and is discarded. This is a training-only authored diagnostic, not independent historical-corpus evaluation or neural training. No full package test run. Preserve all failures; next compare context-bearing edit extraction and alignment alternatives without tuning on these evaluation cases.
