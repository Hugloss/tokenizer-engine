"""EXP057 fit, evaluate, preserve every held-out prediction and gate."""
import argparse
from collections import Counter,defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import numpy as np
from features import VIEWS, FEATURE_NAMES, PairFeatures, typed, validate, conflict
from fixture import make_rows,SYNONYMS,RELATED
from model import fit,nll

SPLITS=("train","dev","test")
SEEDS=(0,17,123)
ALL=(True,)*6
ARMS={"bpe_only":("fixed",(True,)+(False,)*5),"linear":("linear",ALL),
      "fixed":("fixed",ALL),"gate":("gate",ALL),"residual":("residual",ALL),
      **{"gate_minus_"+view:("gate",tuple(i!=j for i in range(6)))
         for j,view in enumerate(VIEWS)}}


def check_splits(rows):
    if len({r.id for r in rows})!=len(rows):
        raise ValueError("duplicate IDs")
    families=defaultdict(set); focus=defaultdict(set); pairs=set()
    counts=Counter()
    for r in rows:
        if r.split not in SPLITS or r.same not in (0,1):
            raise ValueError("invalid split/label")
        families[r.family].add(r.split)
        counts[r.split,r.cohort,r.same]+=1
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
    for cohort in {r.cohort for r in rows}:
        for s,n in zip(SPLITS,(10,4,8)):
            if any(counts[s,cohort,label]!=n for label in (0,1)):
                raise ValueError("unbalanced cohort")


def prepare(rows):
    check_splits(rows)
    groups={s:[r for r in rows if r.split==s] for s in SPLITS}
    train_mentions=[m for r in groups["train"] for m in (r.left,r.right)]
    enc=PairFeatures(train_mentions,SYNONYMS,RELATED)
    x={s:enc.transform([(r.left,r.right) for r in g]) for s,g in groups.items()}
    y={s:np.array([r.same for r in g],dtype=np.int64) for s,g in groups.items()}
    meta={"split_sizes":{s:len(g) for s,g in groups.items()},
          "family_counts":{s:len({r.family for r in g}) for s,g in groups.items()},
          "focus_vocabulary_counts":{s:len({t for r in g for m in (r.left,r.right) for t in typed(m)}) for s,g in groups.items()},
          "feature_names":dict(zip(VIEWS,FEATURE_NAMES)),"bpe_merges":len(enc.bpe.merges),
          "zero_view_counts":{s:{v:int((a==0).all(axis=1).sum()) for v,a in zip(VIEWS,x[s])} for s in SPLITS},
          "test_rows":[{**asdict(r),"literal_conflict":bool(conflict(r.left,r.right))} for r in groups["test"]],
          "test_features":{v:a.tolist() for v,a in zip(VIEWS,x["test"])}}
    # Canonical JSON domain (dataclass tuples become lists).
    meta=json.loads(json.dumps(meta,ensure_ascii=False))
    return groups,x,y,meta


def predictions(p):
    return (p[:,1]>.5).astype(int)


def score(p,y,rows):
    dec=predictions(p)
    right=dec==y
    by={}
    for i,r in enumerate(rows):
        cell=by.setdefault(r["cohort"],{"correct":0,"total":0,"false_positive":0,"false_negative":0})
        cell["total"]+=1;cell["correct"]+=int(right[i])
        cell["false_positive"]+=int(dec[i]==1 and y[i]==0)
        cell["false_negative"]+=int(dec[i]==0 and y[i]==1)
    return {"correct":int(right.sum()),"total":len(y),"accuracy":float(right.mean()),
            "balanced_accuracy":float((right[y==0].mean()+right[y==1].mean())/2),
            "log_loss":nll(p,y),
            "false_positive":int(((dec==1)&(y==0)).sum()),
            "false_negative":int(((dec==0)&(y==1)).sum()),"cohorts":by}


def paired(new,base,y):
    a=predictions(new)==y;b=predictions(base)==y
    return {"corrected":int((a&~b).sum()),"regressed":int((~a&b).sum()),
            "both_correct":int((a&b).sum()),"both_wrong":int((~a&~b).sum())}


def guard(p,rows):
    guarded=p.copy()
    for i,r in enumerate(rows):
        if r["literal_conflict"]:
            guarded[i]=(1.,0.)
    return guarded


def measure(prepared,seed):
    _,x,y,meta=prepared
    arms={};probs={}
    for arm,(kind,mask) in ARMS.items():
        fit_result=fit(x["train"],y["train"],x["dev"],y["dev"],x["test"],seed,mask,kind)
        p=fit_result.probabilities
        if not np.isfinite(p).all() or not np.allclose(p.sum(axis=1),1):
            raise ValueError("invalid probabilities")
        w=fit_result.weights
        probs[arm]=p
        arms[arm]={"kind":kind,"mask":list(mask),"parameters":{
            "stored":fit_result.stored_parameters,"active":fit_result.active_parameters},
            "best_epoch":fit_result.best_epoch,"development_log_loss":fit_result.dev_loss,
            "train_log_loss":fit_result.train_loss,"test":score(p,y["test"],meta["test_rows"]),
            "probabilities":p.tolist(),"predictions":predictions(p).tolist(),
            "weights":None if w is None else w.tolist()}
    p=guard(probs["gate"],meta["test_rows"])
    probs["guarded_gate"]=p
    arms["guarded_gate"]={"source":"gate","test":score(p,y["test"],meta["test_rows"]),
                          "probabilities":p.tolist(),"predictions":predictions(p).tolist(),
                          "overrides":int((predictions(p)!=predictions(probs["gate"])).sum())}
    for arm,p in probs.items():
        if arm!="fixed":
            arms[arm]["paired_vs_fixed"]=paired(p,probs["fixed"],y["test"])
        if arm!="gate":
            arms[arm]["paired_vs_gate"]=paired(p,probs["gate"],y["test"])
    return {"experiment":"EXP057","seed":seed,"metadata":meta,"arms":arms}


def summarize(receipts):
    result={"experiment":"EXP057","seeds":[r["seed"] for r in receipts],"arms":{}}
    for arm in receipts[0]["arms"]:
        vals=[r["arms"][arm] for r in receipts];scores=[a["test"] for a in vals]
        result["arms"][arm]={"mean_accuracy":sum(s["accuracy"] for s in scores)/len(scores),
            "mean_log_loss":sum(s["log_loss"] for s in scores)/len(scores),
            "correct_by_seed":[s["correct"] for s in scores],"test_per_seed":scores[0]["total"],
            "false_positive":sum(s["false_positive"] for s in scores),
            "false_negative":sum(s["false_negative"] for s in scores),
            "parameters":vals[0].get("parameters"),
            "cohorts":{k:{m:sum(s["cohorts"][k][m] for s in scores) for m in scores[0]["cohorts"][k]}
                       for k in scores[0]["cohorts"]}}
        for k in vals[0]:
            if k.startswith("paired_vs_"):
                result["arms"][arm][k]={m:sum(a[k][m] for a in vals) for m in vals[0][k]}
    return result


def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    prepared=prepare(make_rows());receipts=[]
    for seed in SEEDS:
        r=measure(prepared,seed);receipts.append(r)
        dump(args.out/f"receipt_057_seed{seed}.json",r)
        print(f"seed {seed}: {len(ARMS)} fits, one postprocessing guard",flush=True)
    dump(args.out/"receipt_057.json",summarize(receipts))


if __name__=="__main__":
    main()
