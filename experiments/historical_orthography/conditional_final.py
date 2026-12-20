"""Single final-character conditional baseline; includes identity observations."""
from collections import defaultdict, Counter

def fit(rows, unique=False):
    counts=defaultdict(Counter)
    for s,t in (set(rows) if unique else rows):
        if s and len(s)==len(t) and s[:-1]==t[:-1]:
            counts[s[-1]][t[-1]]+=1
    return dict(counts)

def distribution(model, word, alpha=1):
    if alpha<=0: raise ValueError("alpha must be positive")
    if not word: return {"":1.0}
    c=model.get(word[-1],{})
    choices=set(c)|{word[-1]}
    total=sum(c.values())+alpha*len(choices)
    return {word[:-1]+x:(c.get(x,0)+alpha)/total for x in sorted(choices)}

if __name__=="__main__":
    rows=[("lif","liv")]*3+[("chef","chef"),("roff","roff")]
    assert distribution(fit(rows),"bref")=={"bref":3/7,"brev":4/7}
    assert distribution(fit(rows,True),"bref")=={"bref":3/5,"brev":2/5}
