# SEM003 directional feature verification

Source commit 33e52883230e2d0fd13a9b8b824ba81b4320d6af. Reconstructed files matched git hash-object: directional_features.py efd7ba372cd06b6808050600de1cb14d7457197c; test_directional_features.py 58845ff8d248d6e1471dbb16e56d58687ab81f2a.

Independent oracle: enumerate all 64 subsets of bil, lager, fordon, reparerar, inte, ä; compare all 4096 ordered subset pairs using direct membership counts and inclusion-exclusion for union size. Empty subsets represented by punctuation. All five outputs matched for every pair, under hash seeds 0,17,123 with taskset -c 0,1 (12288 comparisons). Committed unittest suite passed 3/3 per seed (9/9).

Executed negative control: premise 'hunden jagar katten', hypotheses 'hunden jagar katten' and 'katten jagar hunden'. Both return coverage 1 in both directions, Jaccard 1, exclusive counts 0. No classifier using only these features can distinguish these inputs. This is a representational collision, not a measured model error.

Isolated exact-source execution only, not full native checkout. No original data, model fit or hosted CI invoked.
