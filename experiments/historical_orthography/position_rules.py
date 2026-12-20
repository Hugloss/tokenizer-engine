"""Authored diagnostic: constrain learned edits by observed word boundaries."""
from collections import Counter
from learned_rules import TRAIN, TEST, NEG

EXTRA = [('sv', w) for w in 'dag död hund bad stad god dator'.split()]


def fit(rows):
    rules = Counter()
    for lang, source, target in rows:
        if source == target:
            continue
        p = s = 0
        while p < min(len(source), len(target)) and source[p] == target[p]:
            p += 1
        while s < min(len(source)-p, len(target)-p) and source[-1-s] == target[-1-s]:
            s += 1
        old, new = source[p:len(source)-s], target[p:len(target)-s]
        if old:
            rules[lang, old, new, p == 0, s == 0] += 1
    return rules


def predict(rules, lang, word, constrained=True):
    return {word[:i]+new+word[i+len(old):]
            for language, old, new, initial, final in rules if language == lang
            for i in range(len(word)) if word.startswith(old, i)
            and (not constrained or (initial == (i == 0) and final == (i+len(old) == len(word))))}


def report(rows, constrained=True):
    rules = fit(rows)
    positives = [(w, t, sorted(predict(rules, l, w, constrained))) for l,w,t in TEST]
    negatives = [(w, sorted(predict(rules, l, w, constrained))) for l,w in NEG+EXTRA]
    return dict(hits=sum(t in c for w,t,c in positives),
                candidates=sum(len(c) for w,t,c in positives)+sum(len(c) for w,c in negatives),
                false_inputs=sum(bool(c) for w,c in negatives),
                positives=positives, negatives=negatives)


if __name__ == '__main__':
    for constrained in (False, True):
        result = report(TRAIN, constrained)
        print(constrained, result)
        assert result == report(TRAIN[::-1], constrained)
        assert report([], constrained)['candidates'] == 0
        assert not predict(fit(TRAIN), 'sv', 'baat', constrained)
