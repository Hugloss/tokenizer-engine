# SEM002 overlap post-review

Source commit 9d91e56f94ae5242b93e6724e9d49e566fa767e2; reconstructed source_identity.py git hash-object matched 96c4a29e28187806c9669b2d2f5d29d6cba4574c.

Independent direct tuple comparison oracle: four pairs (a,b), (b,a), (a,a), (b,b); enumerate all 16 subsets independently for train/dev/test and all six split orders. For each unordered split pair, count equal directed pairs and reversed non-self pairs separately. All 24,576 comparisons passed per hash seed 0,17,123 using taskset -c 0,1. Total 73,728 passed. This was an isolated source execution, not native repository qualification or execution of the committed unittest suite.

No original dataset admitted, no prediction fits, no production changes. Counts are unique directional pair matches per split pair, not unique contaminated rows. No archive authentication or near-duplicate detection.
