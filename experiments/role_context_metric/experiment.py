"""Controlled annotated role-comparison experiment, not a natural-language parser."""
from collections import Counter,defaultdict
from dataclasses import dataclass,asdict
import argparse
import json
from pathlib import Path
import numpy as np

SEEDS=(0,17,123)
ARMS=("bag","order","role","signed_role")
SPLITS=("train","dev","test")
TOPICS=(
    ("skärmen","datorn","systemet","nätet","webbservern"),
    ("betong","väggen","golvet","huset","murningen"),
    ("pengar","konto","betalning","kassan","banksaldot"),
    ("bilen","stationen","fordonet","vägen","perrongen"),
    ("floden","stranden","vattnet","marken","sjöstranden"),
    ("jackan","tyget","plagget","kappan","ytterplagget"),
    ("gitarren","konserten","musiken","sången","tonarten"),
    ("verktyget","metallen","axeln","motorn","svarven"),
)
FOCI=(
    "arm","blad","band","boll","bro","brygga","bänk","docka","dropp","element",
    "fall","ficka","fluga","fot","gren","hål",
    "hylsa","kammare","kappa","kabel","kista","knapp",
    "linje","lösning","mask","nät","pelare","ram","ratt","ring","rot","sax","spole","stav",
)


@dataclass(frozen=True)
class Mention:
    focus: str
    words: tuple[str,...]
    supported: int
    excluded: int


@dataclass(frozen=True)
class Pair:
    id: str
    family: str
    split: str
    phenomenon: str
    left: Mention
    right: Mention
    same: int


def mention(focus,p,n,template):
    if template==0:
        return Mention(focus,("vid",p,"inte",n),1,3)
    if template==1:
        return Mention(focus,("inte",n,"utan",p),3,1)
    if template==2:
        return Mention(focus,("kring",p,"ej",n),1,3)
    if template==3:
        return Mention(focus,("utan",n,"nära",p),3,1)
    raise ValueError("invalid template")


def make_rows():
    combinations=[(i,(i+d)%8) for d in (1,2) for i in range(8)]
    combinations += [(i,(i+3)%8) for i in range(6)]
    combinations += [(i,(i+4)%8) for i in range(8)]+[(i,(i+5)%8) for i in range(4)]
    rows=[]
    for i,(focus,(a,b)) in enumerate(zip(FOCI,combinations)):
        s="train" if i<16 else "dev" if i<22 else "test"
        p,n=TOPICS[a],TOPICS[b]
        j=i%4; anchor=mention(focus,p[j],n[j],i%4)
        # Pair layouts deliberately vary independently of the expected answer.
        for k in range(6):
            if k<2:
                pword,nword=p[j],n[j];phen="same_cues"
            elif k<4:
                pword,nword=p[(j+1)%4],n[(j+2)%4];phen="paraphrase"
            elif k==4:
                pword,nword=p[(j+2)%4],n[j];phen="mixed_template"
            else:
                pword,nword=(p[4],n[4]) if s=="test" else (p[(j+3)%4],n[(j+3)%4])
                phen="test_oov" if s=="test" else "paraphrase"
            template=(i+k)%4
            rows.append(Pair(f"{i:02d}:{k}:p",focus,s,phen,anchor,mention(focus,pword,nword,template),1))
            rows.append(Pair(f"{i:02d}:{k}:n",focus,s,phen,anchor,mention(focus,nword,pword,template),0))
    return tuple(rows)


def validate_mention(m):
    if (not m.focus or len(m.words)!=4 or {m.supported,m.excluded}!={1,3}
            or any(not w or any(c.isspace() for c in w) for w in m.words)
            or m.words[m.supported]==m.words[m.excluded]):
        raise ValueError("invalid role annotation")


def check_splits(rows):
    if len({r.id for r in rows})!=len(rows):
        raise ValueError("duplicate IDs")
    families=defaultdict(set);pairs=set();counts=Counter()
    for r in rows:
        validate_mention(r.left);validate_mention(r.right)
        if r.left.focus!=r.family or r.right.focus!=r.family or r.split not in SPLITS or r.same not in (0,1):
            raise ValueError("invalid family or class")
        families[r.family].add(r.split);counts[r.split,r.same]+=1
        key=frozenset((r.left,r.right))
        if key in pairs:
            raise ValueError("duplicate unordered pair")
        pairs.add(key)
    if any(len(s)!=1 for s in families.values()):
        raise ValueError("family leakage")
    for s,n in zip(SPLITS,(96,36,72)):
        if any(counts[s,c]!=n for c in (0,1)):
            raise ValueError("wrong class balance")


class Encoder:
    def __init__(self,train):
        self.vocab={w:i for i,w in enumerate(sorted({m.words[j] for m in train for j in (m.supported,m.excluded)}))}
        self.width=len(self.vocab)
        if not self.width:
            raise ValueError("empty vocabulary")

    def vector(self,m,arm):
        validate_mention(m);v=self.width;out=np.zeros(2*v)
        sup=m.words[m.supported];exc=m.words[m.excluded]
        if arm=="bag":
            for w in (sup,exc):
                if w in self.vocab:
                    i=self.vocab[w];out[i]+=1;out[i+v]+=1
        elif arm=="order":
            for slot,j in enumerate(sorted((m.supported,m.excluded))):
                w=m.words[j]
                if w in self.vocab:
                    out[slot*v+self.vocab[w]]=1
        elif arm=="role":
            for slot,w in enumerate((sup,exc)):
                if w in self.vocab:
                    out[slot*v+self.vocab[w]]=1
        elif arm=="signed_role":
            for sign,w in ((1,sup),(-1,exc)):
                if w in self.vocab:
                    i=self.vocab[w];out[i]+=sign;out[i+v]-=sign
        else:
            raise ValueError("unknown representation")
        norm=np.linalg.norm(out)
        return out/norm if norm else out

    def transform(self,rows,arm):
        return np.stack([self.vector(r.left,arm) for r in rows]),np.stack([self.vector(r.right,arm) for r in rows])


def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-40,40)))


def log_loss(p,y):
    return float(-np.log(np.clip(np.where(y,p,1-p),1e-15,1)).mean())


class Metric:
    def __init__(self,dim,seed,width=8):
        rng=np.random.default_rng(seed)
        self.w=rng.normal(0,np.sqrt(1/dim),(dim,width));self.b=np.zeros(1)
        self.scale=np.sqrt(width)

    def probability(self,x):
        a,b=x
        return sigmoid(np.sum((a@self.w)*(b@self.w),axis=1)/self.scale+self.b)

    def loss_grad(self,x,y,l2=.0001):
        a,b=x;za=a@self.w;zb=b@self.w
        p=sigmoid((za*zb).sum(axis=1)/self.scale+self.b)
        d=(p-y)/len(y)
        grad=(a.T@(d[:,None]*zb)+b.T@(d[:,None]*za))/self.scale+l2*self.w
        return log_loss(p,y)+.5*l2*float(np.sum(self.w*self.w)),(grad,np.array([d.sum()]))


def fit(train,y,dev,dy,test,seed,epochs=120):
    net=Metric(train[0].shape[1],seed);params=(net.w,net.b)
    m=[np.zeros_like(p) for p in params];v=[np.zeros_like(p) for p in params]
    best=float("inf");checkpoint=None;epoch=0
    for step in range(1,epochs+1):
        loss,g=net.loss_grad(train,y)
        if not np.isfinite(loss) or any(not np.isfinite(a).all() for a in g):
            raise ValueError("nonfinite training")
        for i,p in enumerate(params):
            m[i]=.9*m[i]+.1*g[i];v[i]=.999*v[i]+.001*g[i]**2
            p-=.02*(m[i]/(1-.9**step))/(np.sqrt(v[i]/(1-.999**step))+1e-8)
        d=log_loss(net.probability(dev),dy)
        if d<best:
            best=d;checkpoint=tuple(p.copy() for p in params);epoch=step
    if checkpoint is None:
        raise ValueError("no checkpoint")
    net.w,net.b=checkpoint
    return net.probability(test),{"development_log_loss":best,"best_epoch":epoch,
        "training_log_loss":log_loss(net.probability(train),y),"parameters":net.w.size+net.b.size}


def bound(x,y,rows):
    groups=defaultdict(list)
    for i,(a,b) in enumerate(zip(*x)):
        groups[tuple(sorted((tuple(a),tuple(b))))].append((rows[i].id,int(y[i])))
    mixed=[];correct=0
    for g in groups.values():
        labels=Counter(y for _,y in g);correct+=max(labels.values())
        if len(labels)>1:
            mixed.append({"rows":[list(t) for t in g],"unavoidable_errors":len(g)-max(labels.values())})
    return {"distinct_vectors":len(groups),"mixed_groups":len(mixed),
            "max_correct":correct,"unavoidable_errors":len(y)-correct,"groups":mixed}


def prepare(rows):
    check_splits(rows)
    subsets={s:[r for r in rows if r.split==s] for s in SPLITS}
    encoder=Encoder([m for r in subsets["train"] for m in (r.left,r.right)])
    x={a:{s:encoder.transform(g,a) for s,g in subsets.items()} for a in ARMS}
    y={s:np.array([r.same for r in g]) for s,g in subsets.items()}
    meta={"split_sizes":{s:len(g) for s,g in subsets.items()},"family_counts":{s:len({r.family for r in g}) for s,g in subsets.items()},
          "vocabulary":encoder.vocab,"test_rows":[asdict(r) for r in subsets["test"]],
          "bounds":{a:bound(x[a]["test"],y["test"],subsets["test"]) for a in ARMS},
          "zero_sides":{a:{s:{"left":int((u==0).all(axis=1).sum()),"right":int((v==0).all(axis=1).sum())}
                          for s,(u,v) in g.items()} for a,g in x.items()},
          "test_vectors":{a:{"left":x[a]["test"][0].tolist(),"right":x[a]["test"][1].tolist()} for a in ARMS}}
    return x,y,json.loads(json.dumps(meta,ensure_ascii=False))


def score(dec,y,rows):
    right=dec==y;by={}
    for i,r in enumerate(rows):
        c=by.setdefault(r["phenomenon"],{"correct":0,"total":0,"false_positive":0,"false_negative":0})
        c["correct"]+=int(right[i]);c["total"]+=1
        c["false_positive"]+=int(dec[i]==1 and y[i]==0)
        c["false_negative"]+=int(dec[i]==0 and y[i]==1)
    return {"correct":int(right.sum()),"total":len(y),"accuracy":float(right.mean()),
            "balanced_accuracy":float((right[y==0].mean()+right[y==1].mean())/2),
            "false_positive":int(((dec==1)&(y==0)).sum()),"false_negative":int(((dec==0)&(y==1)).sum()),
            "phenomena":by}


def paired(a,b,y):
    u=a==y;v=b==y
    return {"corrected":int((u&~v).sum()),"regressed":int((~u&v).sum()),
            "both_correct":int((u&v).sum()),"both_wrong":int((~u&~v).sum())}


def measure(prepared,seed):
    x,y,meta=prepared;arms={};decisions={}
    for arm in ARMS:
        a=x[arm]
        p,fit_meta=fit(a["train"],y["train"],a["dev"],y["dev"],a["test"],seed)
        dec=(p>.5).astype(int);decisions[arm]=dec
        arms[arm]={**fit_meta,"probabilities":p.tolist(),"predictions":dec.tolist(),
                   "test":{**score(dec,y["test"],meta["test_rows"]),"log_loss":log_loss(p,y["test"])}}
    a,b=x["signed_role"]["test"]
    dec=((a*b).sum(axis=1)>0).astype(int)
    decisions["exact_signed_overlap"]=dec
    arms["exact_signed_overlap"]={"predictions":dec.tolist(),"test":score(dec,y["test"],meta["test_rows"])}
    for arm,dec in decisions.items():
        if arm!="bag":
            arms[arm]["paired_vs_bag"]=paired(dec,decisions["bag"],y["test"])
    return {"experiment":"EXP059","seed":seed,"arms":arms}


def summarize(receipts):
    out={"experiment":"EXP059","seeds":[r["seed"] for r in receipts],"arms":{}}
    for arm in receipts[0]["arms"]:
        vals=[r["arms"][arm] for r in receipts];scores=[a["test"] for a in vals]
        result={"mean_accuracy":sum(s["accuracy"] for s in scores)/len(scores),
            "correct_by_seed":[s["correct"] for s in scores],"test_per_seed":scores[0]["total"],
            "false_positive":sum(s["false_positive"] for s in scores),"false_negative":sum(s["false_negative"] for s in scores),
            "parameters":vals[0].get("parameters"),
            "phenomena":{k:{m:sum(s["phenomena"][k][m] for s in scores) for m in scores[0]["phenomena"][k]}
                         for k in scores[0]["phenomena"]}}
        if "log_loss" in scores[0]:
            result["mean_log_loss"]=sum(s["log_loss"] for s in scores)/len(scores)
        if arm!="bag":
            result["paired_vs_bag"]={k:sum(a["paired_vs_bag"][k] for a in vals) for k in vals[0]["paired_vs_bag"]}
        out["arms"][arm]=result
    return out


def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    p=prepare(make_rows());dump(args.out/"INPUTS_059.json",p[2])
    receipts=[]
    for seed in SEEDS:
        r=measure(p,seed);receipts.append(r)
        dump(args.out/f"receipt_059_seed{seed}.json",r);print(f"seed {seed}: 4 fits",flush=True)
    dump(args.out/"receipt_059.json",summarize(receipts))


if __name__=="__main__":
    main()
