"""Explicit evidence states, separate from selection and surface preservation."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Evidence:
    surface: str
    context: str
    observations: int
    state: str
    candidates: tuple

def inspect(model, word, width=3, minimum=2, alpha=1):
    if width<1 or minimum<1 or not isfinite(alpha) or alpha<=0:
        raise ValueError("invalid evidence parameters")
    observed=False
    for k in range(min(width,len(word)),0,-1):
        key=word[-k:]
        counts=model.get(key,{})
        n=sum(counts.values())
        observed |= n>0
        if n<minimum: continue
        choices=set(counts)|{word[-1]}
        total=n+alpha*len(choices)
        state="identity_only" if choices=={word[-1]} else "alternatives"
        return Evidence(word,key,n,state,tuple((word[:-1]+x,(counts.get(x,0)+alpha)/total) for x in sorted(choices)))
    return Evidence(word,"",0,"insufficient" if observed else "unknown",())

def decide(evidence):
    if evidence.state in ("unknown","insufficient"): return None
    best=max(p for _,p in evidence.candidates)
    winners=[w for w,p in evidence.candidates if p==best]
    return winners[0] if len(winners)==1 else None
