"""WORD010/SEM004-F3: authored morphology/context fusion diagnostic."""
from collections import Counter
from sem004_context_diagnostic import TRAIN, TEST, tokens
from sem004_packed_diagnostic import packed

# Authored lexical evidence; not learned from an independent corpus.
FORMS = {"axeln": "axel", "kullagret": "kullager", "maskinen": "maskin"}
LEXICON = {"kul", "lager", "axel", "maskin"}


def features(text, morphology=False):
    words = tokens(text)
    if not morphology:
        return words
    out = set(words)
    for word in words:
        lemma = FORMS.get(word, word)
        out.add(lemma)
        graph = packed(lemma, LEXICON)
        # Keep only lexical leaves reachable from valid root analyses.
        pending = [lemma]
        seen = set()
        while pending:
            node = pending.pop()
            if node in seen:
                continue
            seen.add(node)
            for edge in graph[node]:
                if not edge:
                    out.add(node)
                else:
                    pending.extend((edge[0], edge[2]))
    return out - {"lager"}


def run(morphology):
    counts = {}
    for label, text in TRAIN:
        counts.setdefault(label, Counter()).update(features(text, morphology))
    result = []
    for label, text in TEST:
        words = features(text, morphology)
        scores = {k: sum(c[w] for w in words) for k,c in counts.items()}
        best = max(scores.values())
        winners = [k for k,v in scores.items() if v == best]
        result.append((label, winners[0] if best and len(winners)==1 else None))
    return result


if __name__ == "__main__":
    assert features("kullagret", True) == {"kullagret", "kullager", "kul"}
    assert features("lager", True) == set()
    assert run(False) == run(True)
    assert sum(a == b for a,b in run(True)) == 6
    # Negative result: extra features do not help without training overlap.
    for mode in (False, True):
        result = run(mode)
        print(mode, result, sum(a==b for a,b in result))
