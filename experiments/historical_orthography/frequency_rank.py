"""Frequency-supported ranking; counts are evidence, not probabilities."""
from external_edits import fit, candidates

def scores(rules, word, vocabulary, bonus=1):
    if bonus < 0: raise ValueError("negative lexical bonus")
    support={}
    for rule,count in rules.items():
        for candidate in candidates({rule:count},word):
            support[candidate]=support.get(candidate,0)+count
    return {c:n+bonus*(c in vocabulary) for c,n in support.items()}

def select(scored, margin=1):
    if margin <= 0: raise ValueError("margin must be positive")
    ordered=sorted(scored,key=lambda c:(-scored[c],c))
    if not ordered: return None
    if len(ordered)>1 and scored[ordered[0]]-scored[ordered[1]]<margin:
        return None
    return ordered[0]

if __name__=="__main__":
    rules=fit([("lif","liv")]*3+[("lif","lib")])
    assert select(scores(rules,"bref",{"breb"}))=="brev"
    assert select(scores(rules,"bref",{"breb"},2)) is None
    assert select(scores(rules,"bref",{"breb"},3))=="breb"
    assert select(scores(rules,"chef",set()))=="chev"
