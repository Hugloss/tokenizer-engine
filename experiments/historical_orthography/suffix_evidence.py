"""Separate suffix evidence from candidate selection; final-character edits only."""
from collections import Counter, defaultdict
from math import isfinite

def fit(rows, width=3):
    if width<1: raise ValueError("width must be positive")
    counts=defaultdict(Counter)
    for s,t in rows:
        if s and len(s)==len(t) and s[:-1]==t[:-1]:
            for k in range(1,min(width,len(s))+1):
                counts[s[-k:]][t[-1]]+=1
    return dict(counts)

def evidence(model, word, width=3, minimum=2, alpha=1):
    if width<1 or minimum<1 or not isfinite(alpha) or alpha<=0:
        raise ValueError("invalid evidence parameters")
    if not word: return "", {"":1.0}
    for k in range(min(width,len(word)),0,-1):
        key=word[-k:]
        c=model.get(key,{})
        if sum(c.values())>=minimum:
            choices=set(c)|{word[-1]}
            total=sum(c.values())+alpha*len(choices)
            return key,{word[:-1]+x:(c.get(x,0)+alpha)/total for x in sorted(choices)}
    return "",{word:1.0}

def select(distribution):
    """Return no decision on ties; not calibrated confidence."""
    best=max(distribution.values())
    winners=[w for w,p in distribution.items() if p==best]
    return winners[0] if len(winners)==1 else None
