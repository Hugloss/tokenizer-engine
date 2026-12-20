"""WORD010/SEM004-F7: target-local context window ablation, authored diagnostics."""
import re
from collections import Counter
from sem004_context_diagnostic import TRAIN, TEST
from sem004_competing_diagnostic import CHALLENGE


def features(text, radius):
    words = re.findall(r"[^\W\d_]+", text.casefold())
    if words.count("lager") != 1:
        return set()
    i = words.index("lager")
    return set(words[max(0, i-radius):i+radius+1]) - {"lager"}


def run(radius, cases):
    counts = {}
    for label, text in TRAIN:
        counts.setdefault(label, Counter()).update(features(text, radius))
    out = []
    for label, text in cases:
        scores = {k: sum(c[w] for w in features(text, radius)) for k,c in counts.items()}
        best = max(scores.values())
        winners = [k for k,v in scores.items() if v == best]
        out.append((label, winners[0] if best and len(winners)==1 else None))
    return out


def main():
    for radius, expected in ((1,(5,2)), (2,(4,2)), (3,(6,3))):
        results = [run(radius, cases) for cases in (TEST, CHALLENGE)]
        correct = tuple(sum(a==b for a,b in result) for result in results)
        assert correct == expected
        print(radius, correct, results)
    assert not features("lager och lager", 3)
    assert not features("ingen målarfärg", 3)


if __name__ == "__main__":
    main()
