"""Train-only bounded lexical banks and exact scalar evidence reused from EXP057."""
from collections import Counter
import unicodedata
import numpy as np
from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from fixture import load_prior,SYNONYMS,RELATED

prior=load_prior("features")
PairFeatures=prior.PairFeatures
typed=prior.typed
literal=prior.literal
validate=prior.validate
conflict=prior.conflict
VIEWS=prior.VIEWS
SCALAR_NAMES=prior.FEATURE_NAMES
BANKS=("char","sound","context")


def grams(word,nmin=1,nmax=3):
    s="^"+word+"$"
    return {f"{n}:{s[i:i+n]}" for n in range(nmin,nmax+1) for i in range(len(s)-n+1)}


def norm(w):
    return unicodedata.normalize("NFC",w.casefold())


def bank_keys(m):
    validate(m)
    out={b:set() for b in BANKS}
    if not literal(m):
        for _,w in typed(m):
            out["char"].update(grams(w))
            for k in swedish_ascii_variant_keys(w):
                out["sound"].update(k.channel+":"+g for g in grams(k.signature))
    # Preserve directional nearest-token positions, exact word identities,
    # within-side adjacent bigrams and subword cues. No marker from focus.
    for side,words in (("l",tuple(reversed(m.left[-4:]))),("r",m.right[:4])):
        ws=tuple(norm(w) for w in words)
        for i,w in enumerate(ws,1):
            out["context"].add(f"{side}:p{i}:{w}")
            out["context"].add(f"{side}:w:{w}")
            out["context"].update(f"{side}:p{i}:g:{g}" for g in grams(w,2,3))
        for a,b in zip(ws,ws[1:]):
            out["context"].add(f"{side}:pair:{a}>{b}")
    return out


class Encoder:
    def __init__(self,train_mentions,cap=192):
        if not train_mentions:
            raise ValueError("empty train mentions")
        self.scalar=PairFeatures(train_mentions,SYNONYMS,RELATED)
        df={v:Counter() for v in BANKS}
        for m in train_mentions:
            for v,keys in bank_keys(m).items():
                df[v].update(keys)
        self.vocab={v:{k:i for i,k in enumerate(sorted(df[v],key=lambda k:(-df[v][k],k))[:cap])}
                    for v in BANKS}
        self.dims=tuple(max(1,len(self.vocab[v])) for v in BANKS)

    def mention(self,m):
        views=[]
        ks=bank_keys(m)
        for name,d in zip(BANKS,self.dims):
            a=np.zeros(d,dtype=float)
            ids=sorted(self.vocab[name][k] for k in ks[name] if k in self.vocab[name])
            if ids:
                a[ids]=1/np.sqrt(len(ids))
            views.append(a)
        return tuple(views)

    def transform(self,rows):
        # Labels, cohorts and family identifiers never enter the representation.
        s=self.scalar.transform([(r.left,r.right) for r in rows])
        scalar=np.concatenate(s,axis=1)
        left=[self.mention(r.left) for r in rows]
        right=[self.mention(r.right) for r in rows]
        banks=tuple((np.stack([m[i] for m in left]),np.stack([m[i] for m in right]))
                    for i in range(len(BANKS)))
        return scalar,banks


def split_scalar(x):
    """Prior EXP057 six scalar view matrices, exact same feature columns."""
    scalar,_=x
    widths=[len(f) for f in SCALAR_NAMES]
    return tuple(np.split(scalar,np.cumsum(widths)[:-1],axis=1))
