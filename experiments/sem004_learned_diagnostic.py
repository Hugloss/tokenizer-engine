"""WORD010/SEM004-E: synthetic grouped ranking diagnostic, not corpus evidence."""
import math
import random


def fit(rows, seed, epochs=100):
    rng = random.Random(seed)
    weights = [0.0, 0.0]
    for _ in range(epochs):
        order = list(rows)
        rng.shuffle(order)
        for group, features, label in order:
            z = sum(w*x for w,x in zip(weights, features))
            p = 1/(1+math.exp(-max(-40,min(40,z))))
            for i,x in enumerate(features):
                weights[i] += 0.1*((label-p)*x-0.01*weights[i])
    return weights


def rows(groups):
    # Signed differences: candidate A minus candidate B.
    # Context is an oracle-like synthetic feature, not extracted from text.
    return [(g, (prior, context), int(context > 0))
            for g in groups for prior in (-2.0, 2.0)
            for context in (-1.0, 1.0)]


def evaluate(data, weights):
    return sum(int(sum(w*x for w,x in zip(weights,f)) > 0)==y
               for _,f,y in data)


def main():
    train = rows(("train-a","train-b","train-c"))
    test = rows(("test-a","test-b"))
    assert not {r[0] for r in train} & {r[0] for r in test}
    # Group IDs are disjoint, but feature/label patterns deliberately overlap.
    assert {(f,y) for _,f,y in train} == {(f,y) for _,f,y in test}
    print("frequency", evaluate(test, (1,0)), len(test))
    for seed in (17,29,43):
        w = fit(train,seed)
        assert w == fit(train,seed)
        full = evaluate(test,w)
        prior_only = evaluate(test,(w[0],0))
        context_only = evaluate(test,(0,w[1]))
        assert (full, prior_only, context_only) == (8,4,8)
        print(seed, w, full, prior_only, context_only, len(test))


if __name__ == "__main__":
    main()
