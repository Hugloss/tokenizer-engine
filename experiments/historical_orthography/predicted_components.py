"""Lexicon-driven two-component diagnostic; vocabulary is authored, not independent."""
from position_rules import fit, predict
from learned_rules import TRAIN
from component_rules import POS, NEG

VOCAB = frozenset("lif haf bref qvarn tid kraft vatten papper sten chef kaffe stad hus fisk båt qvist berg".split())

def partitions(word, vocabulary):
    for i in range(1, len(word)):
        for link in ("", "s"):
            if word[i:].startswith(link):
                left, right = word[:i], word[i+len(link):]
                if left in vocabulary and right in vocabulary:
                    yield left, link, right

def candidates(rules, word, vocabulary):
    result = set()
    for left, link, right in partitions(word, vocabulary):
        result.update(c+link+right for c in predict(rules, "sv", left))
        result.update(left+link+c for c in predict(rules, "sv", right))
    return result

def report(vocabulary):
    rules = fit(TRAIN)
    pos = [(w,t,candidates(rules,w,vocabulary)) for w,_,t in POS]
    neg = [(w,candidates(rules,w,vocabulary)) for w,_ in NEG]
    return (sum(t in c for w,t,c in pos),sum(len(c) for w,t,c in pos)+sum(len(c) for w,c in neg),sum(bool(c) for w,c in neg))

if __name__ == "__main__":
    print(report(VOCAB), report(VOCAB | {"lön","kopp"}))
    assert report(VOCAB) == (5,7,1)
    assert report(VOCAB | {"lön","kopp"}) == (5,9,3)
    assert report(VOCAB - {"lif"})[0] == 3
    assert report(frozenset()) == (0,0,0)
    assert all(a+l+b == w for w,_,_ in POS for a,l,b in partitions(w,VOCAB))
