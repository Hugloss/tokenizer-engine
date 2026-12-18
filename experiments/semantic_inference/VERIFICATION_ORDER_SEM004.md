# SEM004 ordered feature verification

Source commit 94e434a91a2689a5702aaa01456e61d67ce92c27. Local git hash-object matched directional_features.py efd7ba372cd06b6808050600de1cb14d7457197c, order_features.py ca715df917cc8fbdca8a22f07f9913309bc0d1a3, test_order_features.py b8b8c69c58d3e3ba59a7a425cb2035e656639bb0.

Executed isolated unittest discovery under taskset -c 0,1 and PYTHONHASHSEED 0,17,123: 3/3 each, runtimes .001,.003,.001 s. Independent oracle enumerated all sequences of lengths 0..4 over bil, lager, fordon (empty represented by punctuation), 121 sequences and 14641 ordered pairs per seed. Explicit adjacent-pair lists, deduplication and membership counts independently reproduced all four features; 43923/43923 comparisons passed.

Executed negative control under each seed: premise 'bil lager bil', hypotheses 'lager bil lager' and 'bil lager bil lager'. All nine combined directional and ordered features collide. Synthetic representational limitation, not measured natural-language prediction error. No full checkout, original dataset, model fit or hosted CI.
