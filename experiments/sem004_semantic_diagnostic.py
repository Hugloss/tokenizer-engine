"""WORD010/SEM004-F4: post-hoc semantic associations; development repair only."""
from collections import Counter
from sem004_context_diagnostic import TRAIN, TEST
from sem004_fusion_diagnostic import features

ASSOCIATIONS = {
    "kullager": "mechanical", "mekanikern": "mechanical", "maskin": "mechanical",
    "skikt": "coating", "färg": "coating", "lack": "coating",
}


def semantic_features(text, expand=True):
    words = features(text, True)
    result = {("word", w) for w in words}
    if expand:
        result.update(("concept", ASSOCIATIONS[w]) for w in words if w in ASSOCIATIONS)
    return result


def fit(rows, expand=True):
    counts = {}
    for label, text in rows:
        counts.setdefault(label, Counter()).update(semantic_features(text, expand))
    return counts


def predict(text, counts, expand=True):
    words = semantic_features(text, expand)
    scores = {k: sum(c[w] for w in words) for k,c in counts.items()}
    best = max(scores.values(), default=0)
    winners = [k for k,v in scores.items() if v == best]
    return winners[0] if best and len(winners)==1 else None


def main():
    for expand in (False, True):
        counts = fit(TRAIN, expand)
        result = [(label, predict(text, counts, expand)) for label,text in TEST]
        correct = sum(a==b for a,b in result)
        assert correct == (8 if expand else 6)
        print(expand, result, correct)
    # Association evidence is not a synonym equivalence or a sense guarantee.
    assert ("concept", "coating") in semantic_features("färg")
    assert ("concept", "coating") not in semantic_features("lager")


if __name__ == "__main__":
    main()
