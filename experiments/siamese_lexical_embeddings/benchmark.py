"""Frozen prospective and separately labeled historical transfer evidence."""
import argparse
from collections import Counter,defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import numpy as np
from fixture import make_rows,legacy_rows
from features import Encoder,BANKS,VIEWS,SCALAR_NAMES,typed,validate,conflict,split_scalar
from model import fit,nll

SPLITS=("train","dev","test")
SEEDS=(0,17,123)
ALL=(True,True,True)
ARMS={
    "scalar":("scalar",(False,False,False)),
    "scalar_wide":("scalar_wide",(False,False,False)),
    "prior_fixed":("prior_fixed",(True,)*6),
    "prior_linear":("prior_linear",(True,)*6),
    "rich":("embedding",ALL),
    **{b+"_only":("embedding",tuple(i==j for i in range(3))) for j,b in enumerate(BANKS)},
    **{"minus_"+b:("embedding",tuple(i!=j for i in range(3))) for j,b in enumerate(BANKS)},
}
EVAL=("test","legacy")


def check_splits(rows,legacy):
    if len({r.id for r in rows})!=len(rows):
        raise ValueError("duplicate IDs")
    families=defaultdict(set);focus=defaultdict(set);pairs=set();counts=Counter()
    for r in rows:
        if r.split not in SPLITS or r.same not in (0,1):
            raise ValueError("invalid split/label")
        families[r.family].add(r.split);counts[r.split,r.cohort,r.same]+=1
        for m in (r.left,r.right):
            validate(m)
            for t in typed(m):
                focus[t].add(r.split)
        key=frozenset((r.left,r.right))
        if key in pairs:
            raise ValueError("duplicate unordered pair")
        pairs.add(key)
    if any(len(s)!=1 for s in (*families.values(),*focus.values())):
        raise ValueError("focus or family leakage")
    old={t for r in legacy for m in (r.left,r.right) for t in typed(m)}
    if set(focus)&old:
        raise ValueError("historical test focus reused")
    for cohort in {r.cohort for r in rows}:
        for s,n in zip(SPLITS,(16,6,10)):
            if any(counts[s,cohort,label]!=n for label in (0,1)):
                raise ValueError("unbalanced cohort")


def collision(x,y,rows,rich):
    s,banks=x;groups=defaultdict(list)
    for i,a in enumerate(s):
        key=tuple(a)
        if rich:
            # Weight-sharing and symmetric comparison make each bank's two
            # input vectors unordered, independently for each bank.
            key+=(tuple(tuple(sorted((tuple(left[i]),tuple(right[i]))))
                        for left,right in banks),)
        groups[key].append((rows[i]["id"],int(y[i])))
    mixed=[];bound=0
    for g in groups.values():
        count=Counter(y for _,y in g);bound+=max(count.values())
        if len(count)>1:
            mixed.append({"rows":[list(p) for p in g],"unavoidable_errors":len(g)-max(count.values())})
    return {"rows":len(y),"distinct_vectors":len(groups),"mixed_groups":len(mixed),
            "unavoidable_errors":len(y)-bound,"max_correct":bound,"groups":mixed}


def prepare(rows,legacy):
    check_splits(rows,legacy)
    subsets={s:[r for r in rows if r.split==s] for s in SPLITS}
    subsets["legacy"]=list(legacy)
    train_mentions=[m for r in subsets["train"] for m in (r.left,r.right)]
    enc=Encoder(train_mentions)
    x={s:enc.transform(g) for s,g in subsets.items()}
    y={s:np.array([r.same for r in g],dtype=np.int64) for s,g in subsets.items()}
    meta={"split_sizes":{s:len(g) for s,g in subsets.items()},
          "family_counts":{s:len({r.family for r in g}) for s,g in subsets.items()},
          "focus_vocabulary_counts":{s:len({t for r in g for m in (r.left,r.right) for t in typed(m)}) for s,g in subsets.items()},
          "scalar_names":dict(zip(VIEWS,SCALAR_NAMES)),"bank_vocabulary":enc.vocab,
          "bpe_merges":len(enc.scalar.bpe.merges),"bank_dimensions":dict(zip(BANKS,enc.dims)),
          "zero_bank_sides":{s:{v:{"left":int((a==0).all(axis=1).sum()),"right":int((b==0).all(axis=1).sum())}
                                for v,(a,b) in zip(BANKS,bank)} for s,(_,bank) in x.items()},
          "evaluations":{}}
    for s in EVAL:
        test_rows=[{**asdict(r),"literal_conflict":bool(conflict(r.left,r.right))} for r in subsets[s]]
        scalar,banks=x[s]
        meta["evaluations"][s]={"rows":test_rows,"scalar_features":scalar.tolist(),
           "bank_indices":{name:{"left":[np.flatnonzero(row).tolist() for row in a],
                                 "right":[np.flatnonzero(row).tolist() for row in b]}
                           for name,(a,b) in zip(BANKS,banks)},
           "collision_bound":{"scalar":collision(x[s],y[s],test_rows,False),
                              "rich_input":collision(x[s],y[s],test_rows,True)}}
    return x,y,json.loads(json.dumps(meta,ensure_ascii=False))


def predictions(p):
    return (p[:,1]>.5).astype(int)


def score(p,y,rows):
    dec=predictions(p);right=dec==y;by={}
    for i,r in enumerate(rows):
        cell=by.setdefault(r["cohort"],{"correct":0,"total":0,"false_positive":0,"false_negative":0})
        cell["total"]+=1;cell["correct"]+=int(right[i])
        cell["false_positive"]+=int(dec[i]==1 and y[i]==0)
        cell["false_negative"]+=int(dec[i]==0 and y[i]==1)
    return {"correct":int(right.sum()),"total":len(y),"accuracy":float(right.mean()),
            "balanced_accuracy":float((right[y==0].mean()+right[y==1].mean())/2),
            "log_loss":nll(p,y),"false_positive":int(((dec==1)&(y==0)).sum()),
            "false_negative":int(((dec==0)&(y==1)).sum()),"cohorts":by}


def paired(new,base,y):
    a=predictions(new)==y;b=predictions(base)==y
    return {"corrected":int((a&~b).sum()),"regressed":int((~a&b).sum()),
            "both_correct":int((a&b).sum()),"both_wrong":int((~a&~b).sum())}


def guard(p,rows):
    p=p.copy()
    for i,r in enumerate(rows):
        if r["literal_conflict"]:
            p[i]=(1.,0.)
    return p


def measure(prepared,seed):
    x,y,meta=prepared
    arms={};probabilities={s:{} for s in EVAL}
    for arm,(kind,mask) in ARMS.items():
        data={s:split_scalar(a) for s,a in x.items()} if kind.startswith("prior_") else x
        res=fit(data["train"],y["train"],data["dev"],y["dev"],tuple(data[s] for s in EVAL),
                seed,mask,kind)
        out={"kind":kind,"mask":list(mask),"parameters":{"stored":res.stored_parameters,"active":res.active_parameters},
             "best_epoch":res.best_epoch,"development_log_loss":res.dev_loss,"train_log_loss":res.train_loss,
             "evaluations":{}}
        for s,p in zip(EVAL,res.probabilities):
            if not np.isfinite(p).all() or not np.allclose(p.sum(axis=1),1):
                raise ValueError("invalid probabilities")
            probabilities[s][arm]=p
            out["evaluations"][s]={"score":score(p,y[s],meta["evaluations"][s]["rows"]),
                                    "probabilities":p.tolist(),"predictions":predictions(p).tolist()}
        arms[arm]=out
    arms["guarded_rich"]={"source":"rich","evaluations":{}}
    for s in EVAL:
        p=guard(probabilities[s]["rich"],meta["evaluations"][s]["rows"])
        probabilities[s]["guarded_rich"]=p
        arms["guarded_rich"]["evaluations"][s]={"score":score(p,y[s],meta["evaluations"][s]["rows"]),
            "probabilities":p.tolist(),"predictions":predictions(p).tolist(),
            "overrides":int((predictions(p)!=predictions(probabilities[s]["rich"])).sum())}
        for arm,p in probabilities[s].items():
            for base in ("scalar","prior_fixed"):
                if arm!=base:
                    arms[arm]["evaluations"][s]["paired_vs_"+base]=paired(p,probabilities[s][base],y[s])
    return {"experiment":"EXP058","seed":seed,"arms":arms}


def summarize(receipts):
    result={"experiment":"EXP058","seeds":[r["seed"] for r in receipts],"evaluations":{}}
    for s in EVAL:
        out={}
        for arm in receipts[0]["arms"]:
            vals=[r["arms"][arm] for r in receipts]
            ev=[a["evaluations"][s] for a in vals];scores=[e["score"] for e in ev]
            out[arm]={"mean_accuracy":sum(a["accuracy"] for a in scores)/len(scores),
                "mean_log_loss":sum(a["log_loss"] for a in scores)/len(scores),
                "correct_by_seed":[a["correct"] for a in scores],"test_per_seed":scores[0]["total"],
                "false_positive":sum(a["false_positive"] for a in scores),
                "false_negative":sum(a["false_negative"] for a in scores),
                "parameters":vals[0].get("parameters"),
                "cohorts":{k:{m:sum(a["cohorts"][k][m] for a in scores) for m in scores[0]["cohorts"][k]}
                           for k in scores[0]["cohorts"]}}
            for k in ev[0]:
                if k.startswith("paired_vs_"):
                    out[arm][k]={m:sum(a[k][m] for a in ev) for m in ev[0][k]}
        result["evaluations"][s]=out
    return result


def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    prepared=prepare(make_rows(),legacy_rows())
    dump(args.out/"INPUTS_058.json",prepared[2])
    receipts=[]
    for seed in SEEDS:
        r=measure(prepared,seed);receipts.append(r)
        dump(args.out/f"receipt_058_seed{seed}.json",r)
        print(f"seed {seed}: {len(ARMS)} fits and separate legacy transfer",flush=True)
    dump(args.out/"receipt_058.json",summarize(receipts))


if __name__=="__main__":
    main()
