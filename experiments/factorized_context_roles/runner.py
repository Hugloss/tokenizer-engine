"""Crossed role generalization and frozen contextual metric transfer."""
import argparse
from dataclasses import asdict
import gzip
import json
from pathlib import Path
import numpy as np
from cases import ROOT,old_fixture,make_rows,validate,SPLITS
from model import FactorEncoder,reject
from extractor import Encoder,fit,probabilities,nll,extract,words,rule
from benchmark import (SEEDS,restore_metric,role_row,role_score,transfer,transfer_score,
                       byte_span,dump)

OLD=ROOT/"experiments/automatic_context_roles"
MODES=("raw","structured","unbounded","factorized")
HERE=Path(__file__).resolve().parent

def record(c):
    return {**asdict(c),"focus_bytes":byte_span(c.text,c.focus),
            "gold_bytes":None if c.gold is None else [byte_span(c.text,s) for s in c.gold],
            "scope":[w.span for w in words(c.text,c.focus)]}

def prepare():
    rows=make_rows();validate(rows)
    groups={s:tuple(c for c in rows if c.split==s) for s in SPLITS}
    old=old_fixture.make_rows();oldgroups={s:tuple(c for c in old if c.split==s) for s in SPLITS}
    enc={m:Encoder(groups["train"],m) if m!="factorized" else FactorEncoder(groups["train"]) for m in MODES}
    enc["frozen"]=Encoder(oldgroups["train"],"structured")
    data={m:{s:e.encode(g) for s,g in groups.items()} for m,e in enc.items()}
    olddata={s:enc["frozen"].encode(g) for s,g in oldgroups.items()}
    metadata={"records":{s:[record(c) for c in g] for s,g in groups.items()},
              "vocabularies":{m:e.vocab for m,e in enc.items()},
              "test_candidates":{m:data[m]["test"].spans for m in enc}}
    return groups,data,olddata,json.loads(json.dumps(metadata,ensure_ascii=False))


def frozen_fit(data,seed):
    w,meta=fit(data["train"],data["dev"],seed);p=probabilities(data["test"],w)
    with gzip.open(OLD/f"receipt_060_seed{seed}.json.gz","rt") as f:expected=json.load(f)["models"]["structured"]
    if {**meta,"test_nll":nll(data["test"],p),"candidate_probabilities":p.tolist()}!=expected:
        raise ValueError("EXP060 frozen replay mismatch")
    return w,meta,len(p)


def role_outputs(rows,data,p,threshold,guard=False):
    preds=extract(data,p,threshold)
    out=[]
    for c,(selected,confidence,raw) in zip(rows,preds):
        reason=reject(c.text,c.focus,selected) if guard else None
        r=role_row(c,None if reason else selected,confidence,raw)
        if guard:r["guard_reason"]=reason
        out.append(r)
    return out


def cross(rows,roles,pairs):
    by_id={r["id"]:r for r in pairs};out={}
    for c,r in zip(rows,roles):
        if c.anchor:continue
        key="|".join((c.wording,c.layout,c.cue_status))
        g=out.setdefault(key,dict(n=0,role_exact=0,pair_safe=0,pair_raw=0,selected=0,unsafe_pair=0))
        got=None if r["selected"] is None else tuple(tuple(s) for s in r["selected"])
        pair=by_id[c.id];g["n"]+=1;g["role_exact"]+=got==c.gold
        g["pair_safe"]+=pair["decision"]==pair["safe_expected"];g["pair_raw"]+=pair["decision"]==pair["expected"]
        g["selected"]+=got is not None
        g["unsafe_pair"]+=pair["safe_expected"]=="abstain" and pair["decision"]!="abstain"
    return out


def evaluate(rows,arms,net,enc):
    out={}
    for arm,roles in arms.items():
        pairs=transfer(rows,roles,net,enc)
        guard={k:sum(r.get("guard_reason")==k for r in roles) for k in ("scope","duplicate","operator_cue","uncertain","no_contrast")}
        out[arm]={"rows":roles,"role_score":role_score(rows,roles),"pair_rows":pairs,"pair_score":transfer_score(pairs),
                  "cross":cross(rows,roles,pairs),"guard_counts":guard}
    return out


def reconstruct_arms(rows,data,models):
    arms={}
    for mode,m in models.items():
        d=data[mode]["test"];p=np.asarray(m["candidate_probabilities"])
        if p.shape!=(len(d.x),) or not np.isfinite(p).all() or (p<0).any() or (p>1).any():
            raise ValueError("invalid candidate probabilities")
        if not np.allclose(np.add.reduceat(p,d.starts),1,rtol=0,atol=1e-12):
            raise ValueError("invalid group probabilities")
        if nll(d,p)!=m["test_nll"]:raise ValueError("test NLL mismatch")
        if m["threshold"] not in (0.,.35,.50,.65,.80):raise ValueError("invalid cutoff")
        for label,t in (("argmax",0.),("selective",m["threshold"])):
            arms[f"{mode}_{label}"]=role_outputs(rows,d,p,t)
            if mode=="factorized":arms[f"factorized_guard_{label}"]=role_outputs(rows,d,p,t,True)
    arms["rule"]=[role_row(c,p,None,p) for c in rows for p in [rule(words(c.text,c.focus))]]
    arms["oracle"]=[role_row(c,c.gold,None,c.gold) for c in rows]
    return arms


def measure(prepared,seed):
    groups,data,olddata,_=prepared;rows=groups["test"]
    models={};oldw,oldmeta,oldn=frozen_fit(olddata,seed)
    for m in (*MODES,"frozen"):
        d=data[m];w,meta=(oldw,oldmeta) if m=="frozen" else fit(d["train"],d["dev"],seed)
        p=probabilities(d["test"],w)
        models[m]={**meta,"test_nll":nll(d["test"],p),"candidate_probabilities":p.tolist()}
    net,enc,replay=restore_metric(seed)
    arms=reconstruct_arms(rows,data,models)
    return {"experiment":"EXP061","seed":seed,"frozen_replay_probabilities":oldn,"metric_replay":replay,
            "models":models,"arms":evaluate(rows,arms,net,enc)}


def summarize(receipts):
    result={"experiment":"EXP061","seeds":[r["seed"] for r in receipts],"arms":{},
            "thresholds":{m:[r["models"][m]["threshold"] for r in receipts] for m in (*MODES,"frozen")}}
    for arm in receipts[0]["arms"]:
        entry={}
        for metric in ("role_score","pair_score"):
            scores=[r["arms"][arm][metric] for r in receipts]
            e={k:sum(s[k] for s in scores) for k,v in scores[0].items() if isinstance(v,int)}
            e["accuracy"]=e["correct"]/e["total"];e["correct_by_seed"]=[s["correct"] for s in scores]
            entry[metric]=e
        for metric in ("cross","guard_counts"):
            parts=[r["arms"][arm][metric] for r in receipts]
            if metric=="cross":
                entry[metric]={k:{x:sum(p[k][x] for p in parts) for x in v} for k,v in parts[0].items()}
            else:entry[metric]={k:sum(p[k] for p in parts) for k in parts[0]}
        result["arms"][arm]=entry
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    prepared=prepare();dump(args.out/"INPUTS_061.json",prepared[3])
    receipts=[]
    for seed in SEEDS:
        r=measure(prepared,seed);receipts.append(r);dump(args.out/f"receipt_061_seed{seed}.json",r)
        print(f"seed {seed}: four new fits, frozen role and signed metric exact replay",flush=True)
    dump(args.out/"receipt_061.json",summarize(receipts))

if __name__=="__main__":main()
