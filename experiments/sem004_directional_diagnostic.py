"""WORD010/SEM004-F8/F11: occurrence-specific directional lexical evidence."""
import re
from collections import Counter
from sem004_context_diagnostic import TRAIN, TEST
from sem004_competing_diagnostic import CHALLENGE


def occurrences(text, target="lager", radius=3):
    if type(radius) is not int or radius < 1:
        raise ValueError("radius must be positive")
    words = list(re.finditer(r"[^\W\d_]+", text))
    for i, match in enumerate(words):
        if match.group().casefold() != target.casefold():
            continue
        evidence = set()
        for j in range(max(0,i-radius), min(len(words),i+radius+1)):
            word = words[j].group().casefold()
            if word != target.casefold():
                evidence.add(("left" if j<i else "right", word))
        yield match.span(), evidence


def fit(rows):
    counts = {}
    for label, text in rows:
        matches = list(occurrences(text))
        if len(matches) != 1:
            raise ValueError("training requires one annotated occurrence")
        counts.setdefault(label, Counter()).update(matches[0][1])
    return counts


def predict(text, counts):
    result = []
    for span, evidence in occurrences(text):
        scores = {k: sum(c[w] for w in evidence) for k,c in counts.items()}
        best = max(scores.values(), default=0)
        winners = [k for k,v in scores.items() if v == best]
        result.append((span, winners[0] if best and len(winners)==1 else None))
    return result


def main():
    counts = fit(TRAIN)
    for cases in (TEST, CHALLENGE):
        results = [(label, predict(text, counts)) for label,text in cases]
        print(results)
        print("correct", sum(len(p)==1 and p[0][1]==label for label,p in results), len(cases))
    text = "Lager och lager"
    assert [text[a:b] for (a,b),_ in predict(text, counts)] == ["Lager","lager"]
    assert predict("ingen färg", counts) == []


if __name__ == "__main__":
    main()
