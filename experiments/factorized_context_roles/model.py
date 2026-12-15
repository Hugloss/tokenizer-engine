"""Factorized role-local category features, retaining source span hypotheses."""
from collections import Counter
import numpy as np
from cases import old_fixture
from extractor import words,Packed,NEG,UNCERTAIN,NONCUE

# Predeclared coarse operators; unknown lexical items are content. This is
# hand-authored abstract grammar, not learned Swedish POS tagging.
FUNCTION=frozenset(("vid","med","kring","nära","av","till","på","om","för","och","är","enligt"))
OPEN=frozenset(("gäller","avser","hör","syftar","handlar","kopplas","beskriver","betyder"))
CONTRAST=frozenset(("men","dock","utan","snarare","hellre","än"))
def cat(w):
    if w in NEG:return "NEG"
    if w in UNCERTAIN:return "UNCERTAIN"
    if w=="utan":return "RESET"
    if w in ("snarare","hellre","än"):return "EXCLUDE"
    if w in CONTRAST:return "CONTRAST"
    if w in FUNCTION:return "FUNCTION"
    if w in OPEN:return "OPEN"
    return "CONTENT"

def seq(xs):return "|".join(xs)

def role_keys(cats,i,role):
    f={f"{role}:own:{cats[i]}",f"{role}:pos:{min(i,6)}",f"{role}:end:{min(len(cats)-1-i,6)}"}
    for d in (-3,-2,-1,1,2,3):
        v=cats[i+d] if 0<=i+d<len(cats) else "EDGE"
        f.add(f"{role}:near:{d}:{v}")
    f.add(f"{role}:previous:{seq(cats[max(0,i-3):i])}")
    f.add(f"{role}:following:{seq(cats[i+1:i+4])}")
    nearest=next(((i-j,cats[j]) for j in range(i-1,-1,-1) if cats[j] in ("NEG","RESET","EXCLUDE","CONTRAST")),None)
    f.add(f"{role}:operator:{nearest}")
    return f

def candidate_features(text,focus):
    ts=words(text,focus,True);ws=tuple(t.norm for t in ts);cs=tuple(cat(w) for w in ws)
    shape={f"length:{len(ws)}",f"distinct:{len(set(ws))==len(ws)}",f"contents:{min(cs.count('CONTENT'),5)}",
           f"negations:{min(cs.count('NEG'),3)}",f"uncertain:{'UNCERTAIN' in cs}",
           f"reset:{'RESET' in cs}",f"exclude:{'EXCLUDE' in cs}"}
    shape.update("cat:"+x for x in cs)
    shape.update("adj:"+seq(cs[i:i+2]) for i in range(len(cs)-1))
    spans=[None];keys=[{"null"}|{"null:"+k for k in shape}]
    role=[(role_keys(cs,i,"support"),role_keys(cs,i,"exclude")) for i in range(len(ts))]
    for i in range(len(ts)):
        for j in range(len(ts)):
            if i==j:continue
            lo,hi=sorted((i,j))
            features={"pair",f"order:{i<j}",f"distance:{min(hi-lo,8)}",f"same:{ws[i]==ws[j]}",
                      "between:"+seq(cs[lo+1:hi]),f"both_content:{cs[i]==cs[j]=='CONTENT'}"}
            features.update(role[i][0]);features.update(role[j][1]);features.update("pair:"+k for k in shape)
            spans.append((ts[i].span,ts[j].span));keys.append(features)
    return tuple(spans),tuple(keys)

class FactorEncoder:
    def __init__(self,train,cap=384):
        df=Counter()
        for c in train:
            for keys in candidate_features(c.text,c.focus)[1]:df.update(keys)
        self.vocab={k:i for i,k in enumerate(sorted(df,key=lambda k:(-df[k],k))[:cap])}

    def encode(self,cases):
        spans=[];features=[];lengths=[];gold=[];starts=[];offset=0
        for c in cases:
            s,k=candidate_features(c.text,c.focus)
            if c.gold not in s:raise ValueError("gold not in scope")
            starts.append(offset);gold.append(offset+s.index(c.gold));lengths.append(len(s));offset+=len(s)
            spans.append(s);features.extend(k)
        x=np.zeros((offset,len(self.vocab)),dtype=float)
        for i,k in enumerate(features):
            ids=sorted(self.vocab[v] for v in k if v in self.vocab)
            if ids:x[i,ids]=1/np.sqrt(len(ids))
        return Packed(x,np.asarray(starts),np.asarray(lengths),np.asarray(gold),tuple(spans))

def reject(text,focus,spans):
    if spans is None:return None
    t=words(text,focus);by={w.span:w.norm for w in t}
    if not set(spans)<=set(by):return "scope"
    p,n=(by[s] for s in spans)
    if p==n:return "duplicate"
    if cat(p)!="CONTENT" or cat(n)!="CONTENT":return "operator_cue"
    cs={cat(w.norm) for w in t}
    if "UNCERTAIN" in cs:return "uncertain"
    if not cs&{"NEG","RESET","EXCLUDE","CONTRAST"}:return "no_contrast"
    return None
