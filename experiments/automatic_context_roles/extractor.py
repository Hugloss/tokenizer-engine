"""Experimental raw source span pairs and train-only grouped log-linear ranker."""
from collections import Counter
from dataclasses import dataclass
import re
import unicodedata
import numpy as np

TOKEN=re.compile(r"[^\W_]+(?:[-'][^\W_]+)*",re.UNICODE)
HARD=re.compile(r"[;.!?\r\n]")
NEG=frozenset(("inte","ej","aldrig"))
POS=frozenset(("gäller","avser","för","till","utan","men","på","om","betyder"))
UNCERTAIN=frozenset(("eller","kanske","oklar","osäkert"))
OPENERS=(("hör","till"),("gäller",),("avser",),("för",))
NONCUE=NEG|POS|UNCERTAIN|frozenset(("snarare","än","och","enligt","syftar","handlar","beskriver","är"))

@dataclass(frozen=True)
class Word:
    text:str
    start:int
    end:int

    @property
    def norm(self):
        return unicodedata.normalize("NFC",self.text.casefold())

    @property
    def span(self):
        return self.start,self.end


def words(text,focus,bounded=True):
    a,b=focus
    matches=list(TOKEN.finditer(text))
    f=next((m for m in matches if m.span()==(a,b)),None)
    if f is None:
        raise ValueError("focus is not exact source word span")
    normalized=unicodedata.normalize("NFC",f.group().casefold())
    end=len(text)
    if bounded:
        marker=HARD.search(text,b)
        if marker:
            end=marker.start()
    tokens=[]
    for m in matches:
        if m.start()<b:
            continue
        if m.end()>end or len(tokens)>=16:
            break
        w=Word(m.group(),m.start(),m.end())
        if bounded and w.norm==normalized:
            break
        tokens.append(w)
    return tuple(tokens)


def rule(tokens):
    w=tuple(t.norm for t in tokens)
    if any(t in UNCERTAIN for t in w):
        return None
    for op in OPENERS:
        if w[:len(op)]!=op:
            continue
        offset=len(op);r=w[offset:]
        idx=None
        if len(r)==3 and r[1] in NEG:
            idx=(0,2)
        elif len(r)==4 and r[0] in NEG and r[2]=="utan":
            idx=(3,1)
        elif len(r)==4 and r[1]=="men" and r[2] in NEG:
            idx=(0,3)
        elif len(r)==4 and r[1:3]==("snarare","än"):
            idx=(0,3)
        if idx is not None:
            i,j=idx
            if r[i]!=r[j] and r[i] not in NONCUE and r[j] not in NONCUE:
                return tokens[i+offset].span,tokens[j+offset].span
    return None


def category(w):
    if w in NEG:return "neg"
    if w=="utan":return "reversal"
    if w=="men":return "contrast"
    if w in UNCERTAIN:return "uncertain"
    if w in POS:return "opener"
    if w in ("snarare","än"):return "rather"
    if w in NONCUE:return "function"
    return "other"

def seq(xs):
    return "|".join(xs)

def local_keys(tokens,i,role,structured):
    w=tuple(t.norm for t in tokens);out=set()
    out.add(f"{role}:position:{min(i,8)}")
    out.add(f"{role}:reverse-position:{min(len(w)-1-i,8)}")
    out.add(f"{role}:word:{w[i]}")
    for d in (-2,-1,1,2):
        t=w[i+d] if 0<=i+d<len(w) else "EDGE"
        out.add(f"{role}:offset:{d}:{t}")
        if structured:
            out.add(f"{role}:class:{d}:{category(t)}")
    out.add(f"{role}:prev2:{seq(w[max(0,i-2):i])}")
    out.add(f"{role}:next2:{seq(w[i+1:i+3])}")
    if structured:
        out.add(f"{role}:own:{category(w[i])}")
        if i and w[i-1] in NEG:
            out.add(f"{role}:immediately-negated")
        if i and w[i-1]=="utan":
            out.add(f"{role}:reversed")
        if i>=2 and w[i-2:i]==("snarare","än"):
            out.add(f"{role}:rather-exclusion")
        if i and w[i-1] in POS:
            out.add(f"{role}:follows-positive-marker")
    return out


def candidates(text,focus,mode):
    tokens=words(text,focus,bounded=mode!="unbounded")
    w=tuple(t.norm for t in tokens)
    structured=mode!="raw"
    proposed=rule(tokens) if structured else None
    global_keys={f"length:{min(len(w),16)}"}
    global_keys.update(f"word:{t}" for t in w)
    global_keys.update("bigram:"+seq(w[i:i+2]) for i in range(len(w)-1))
    if structured:
        global_keys.add(f"uncertain:{any(t in UNCERTAIN for t in w)}")
        global_keys.add(f"neg-count:{min(sum(t in NEG for t in w),3)}")
        global_keys.add(f"duplicate-word:{len(set(w))!=len(w)}")
        global_keys.add(f"rule-available:{proposed is not None}")
        global_keys.update("cat-bigram:"+seq(tuple(category(t) for t in w[i:i+2])) for i in range(len(w)-1))
    spans=[None]
    keys=[{"null"}|{"null:"+k for k in global_keys}]
    loc=[(local_keys(tokens,i,"p",structured),local_keys(tokens,i,"n",structured)) for i in range(len(tokens))]
    for i in range(len(w)):
        for j in range(len(w)):
            if i==j:
                continue
            pair=tokens[i].span,tokens[j].span
            lo,hi=sorted((i,j));mid=w[lo+1:hi]
            features={"pair",f"order:{i<j}",f"distance:{min(hi-lo,8)}",
                      "between:"+seq(mid),"same-word:"+str(w[i]==w[j])}
            features.update("between-word:"+t for t in mid)
            features.update(loc[i][0]);features.update(loc[j][1])
            features.update("pair:"+k for k in global_keys)
            if structured:
                features.add("between-class:"+seq(tuple(category(t) for t in mid)))
                features.add("grammar-match:"+str(pair==proposed))
                features.add("both-content:"+str(w[i] not in NONCUE and w[j] not in NONCUE))
            spans.append(pair);keys.append(features)
    return tuple(spans),tuple(keys)


@dataclass
class Packed:
    x:np.ndarray
    starts:np.ndarray
    lengths:np.ndarray
    gold:np.ndarray
    spans:tuple


class Encoder:
    def __init__(self,train,mode,cap=384):
        self.mode=mode
        df=Counter()
        for c in train:
            _,keys=candidates(c.text,c.focus,mode)
            for k in keys:
                df.update(k)
        self.vocab={k:i for i,k in enumerate(sorted(df,key=lambda k:(-df[k],k))[:cap])}

    def encode(self,cases):
        spans=[];features=[];lengths=[];gold=[];starts=[];offset=0
        for c in cases:
            s,k=candidates(c.text,c.focus,self.mode)
            if c.gold not in s:
                raise ValueError(f"gold span not in candidate set: {c.id}")
            starts.append(offset);gold.append(offset+s.index(c.gold));lengths.append(len(s));offset+=len(s)
            spans.append(s);features.extend(k)
        x=np.zeros((offset,len(self.vocab)),dtype=float)
        for i,k in enumerate(features):
            ids=sorted(self.vocab[v] for v in k if v in self.vocab)
            if ids:x[i,ids]=1/np.sqrt(len(ids))
        return Packed(x,np.asarray(starts),np.asarray(lengths),np.asarray(gold),tuple(spans))


def probabilities(data,w):
    logits=data.x@w
    maximum=np.maximum.reduceat(logits,data.starts)
    exp=np.exp(logits-np.repeat(maximum,data.lengths))
    denominator=np.add.reduceat(exp,data.starts)
    return exp/np.repeat(denominator,data.lengths)


def nll(data,p):
    return float(-np.log(np.clip(p[data.gold],1e-15,1)).mean())


def loss_grad(data,w,l2=.0001):
    p=probabilities(data,w)
    value=nll(data,p)+.5*l2*float(w@w)
    delta=p.copy();delta[data.gold]-=1
    return value,data.x.T@delta/len(data.gold)+l2*w


def extract(data,p,threshold):
    results=[]
    for start,length,spans in zip(data.starts,data.lengths,data.spans):
        local=p[start:start+length];j=int(local.argmax())
        raw=spans[j]
        selected=raw if raw is not None and local[j]>=threshold else None
        results.append((selected,float(local[j]),raw))
    return tuple(results)


def fit(train,dev,seed,epochs=100):
    rng=np.random.default_rng(seed);w=rng.normal(0,.01,train.x.shape[1])
    m=np.zeros_like(w);v=np.zeros_like(w);best=float("inf");checkpoint=None;epoch=0
    for step in range(1,epochs+1):
        loss,g=loss_grad(train,w)
        if not np.isfinite(loss) or not np.isfinite(g).all():raise ValueError("nonfinite fit")
        m=.9*m+.1*g;v=.999*v+.001*g*g
        w-=.04*(m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8)
        d=nll(dev,probabilities(dev,w))
        if d<best:
            best=d;checkpoint=w.copy();epoch=step
    if checkpoint is None:raise ValueError("no checkpoint")
    p=probabilities(dev,checkpoint)
    truths=[s[g-start] for s,g,start in zip(dev.spans,dev.gold,dev.starts)]
    best_cut=max((0.,.35,.50,.65,.80),key=lambda t:(sum(a[0]==b for a,b in zip(extract(dev,p,t),truths)),t))
    return checkpoint,{"best_epoch":epoch,"development_nll":best,
                       "train_nll":nll(train,probabilities(train,checkpoint)),"threshold":best_cut,
                       "parameters":len(checkpoint)}
