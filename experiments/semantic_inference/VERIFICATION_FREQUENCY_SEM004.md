# SEM004 frequency verification

Implementation commit 2817320343cbd9587f919c1f7d9c513ab3f902f3. Local git hash-object and fetched GitHub blob both 74cd491387c42cd5c1afa4dab863b38c616624d9.

Executed all 121 sequences of length 0..4 over bil, lager, fordon, crossed with themselves. Oracle matches each premise token to a remaining hypothesis token and removes it; computes three coverage/union ratios. Empty sequences represented by punctuation. 14641/14641 comparisons per seed 0,17,123 using taskset -c 0,1; total 43923 passed.

Premise bil lager bil: hypothesis lager bil lager gives (2/3,2/3,1/2); bil lager bil lager gives (1,3/4,3/4), observed under all seeds. Resolves previous synthetic collision only. No original data, model fit, full checkout or hosted CI. Frequency features still discard order and semantic roles; lexical preparation remains duplicated.
