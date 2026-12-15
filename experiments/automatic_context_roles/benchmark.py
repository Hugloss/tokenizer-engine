"""Role extraction and source-bound transfer using reconstructed prior metric."""
import argparse
from collections import Counter,defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import numpy as np
from fixture import make_rows,prior,FOCI
from extractor import words,rule,Encoder,fit,probabilities,extract,nll

SPLITS=("train","dev","test")
SEEDS=(0,17,123)
MODES=("raw","structured","unbounded")
ROOT=Path(__file__).resolve().parents[2]

def check_splits(rows):
    if len({c.id for c in rows})!=len(rows):raise ValueError("duplicate IDs")
    families=defaultdict(set);counts=Counter()
    for c in rows:
        families[c.family.casefold()].add(c.split)
        counts[c.split,c.anchor,c.expected]+=1
        if c.text[slice(*c.focus)].casefold()!=c.family.casefold():
            raise ValueError("invalid focus")
        t=words(c.text,c.focus,True);spans={w.span for w in t}
        if c.gold is not None:
            if len(c.gold)!=2 or not set(c.gold)<=spans or c.gold[0]==c.gold[1]:
                raise ValueError("invalid role spans")
            if c.text[slice(*c.gold[0])].casefold()==c.text[slice(*c.gold[1])].casefold():
                raise ValueError("conflicting gold roles")
        elif c.expected!="abstain":
            raise ValueError("missing gold")
    if any(len(s)!=1 for s in families.values()):raise ValueError("family leakage")
    for s,k in zip(SPLITS,(16,6,12)):
        if not (counts[s,True,"same"]==k and
                counts[s,False,"same"]==4*k and counts[s,False,"different"]==4*k and counts[s,False,"abstain"]==4*k):
            raise ValueError("unexpected balance")
    # Old held-out words read only to enforce disjointness. No labels used.
    old=json.loads((ROOT/"experiments/adaptive_pair_fusion/receipt_057_seed0.json").read_text())["metadata"]["test_rows"]
    new=json.loads((ROOT/"experiments/siamese_lexical_embeddings/INPUTS_058.json").read_text())["evaluations"]["test"]["rows"]
    prior_test={w["surface"].casefold() for row in old+new if row["cohort"]=="context" for w in row["left"]["focus"]}
    prior_test|={r.family.casefold() for r in prior.make_rows() if r.split=="test"}
    if set(families)&prior_test:raise ValueError("prior held-out context focus leakage")


def byte_span(text,span):
    return [len(text[:i].encode("utf-8")) for i in span]


def data_record(c):
    return {**asdict(c),"focus_bytes":byte_span(c.text,c.focus),
            "gold_bytes":None if c.gold is None else [byte_span(c.text,s) for s in c.gold],
            "scope":[w.span for w in words(c.text,c.focus,True)]}


def prepare(rows):
    check_splits(rows)
    subsets={s:tuple(c for c in rows if c.split==s) for s in SPLITS}
    enc={m:Encoder(subsets["train"],m) for m in MODES}
    data={m:{s:e.encode(g) for s,g in subsets.items()} for m,e in enc.items()}
    meta={"split_sizes":{s:len(g) for s,g in subsets.items()},
          "family_counts":{s:len({c.family for c in g}) for s,g in subsets.items()},
          "records":{s:[data_record(c) for c in g] for s,g in subsets.items()},
          "vocabularies":{m:e.vocab for m,e in enc.items()},
          "test_candidates":{m:data[m]["test"].spans for m in MODES}}
    return subsets,data,json.loads(json.dumps(meta,ensure_ascii=False))


def restore_metric(seed):
    # Reconstruct the frozen EXP059 fit exactly, no adjustment or refit on
    # new cases. Verify original checkpoint outcome against original receipt.
    rows=prior.make_rows();x,y,meta=prior.prepare(rows);a=x["signed_role"]
    train,dev=a["train"],a["dev"];net=prior.Metric(train[0].shape[1],seed)
    params=(net.w,net.b);m=[np.zeros_like(p) for p in params];v=[np.zeros_like(p) for p in params]
    best=float("inf");checkpoint=None;epoch=0
    for step in range(1,121):
        loss,g=net.loss_grad(train,y["train"])
        if not np.isfinite(loss) or any(not np.isfinite(z).all() for z in g):raise ValueError("nonfinite prior fit")
        for i,p in enumerate(params):
            m[i]=.9*m[i]+.1*g[i];v[i]=.999*v[i]+.001*g[i]**2
            p-=.02*(m[i]/(1-.9**step))/(np.sqrt(v[i]/(1-.999**step))+1e-8)
        d=prior.log_loss(net.probability(dev),y["dev"])
        if d<best:
            best=d;checkpoint=tuple(p.copy() for p in params);epoch=step
    if checkpoint is None:raise ValueError("no prior checkpoint")
    net.w,net.b=checkpoint
    expected=json.loads((ROOT/f"experiments/role_context_metric/receipt_059_seed{seed}.json").read_text())["arms"]["signed_role"]
    if (net.probability(a["test"]).tolist()!=expected["probabilities"] or
        epoch!=expected["best_epoch"] or best!=expected["development_log_loss"] or
        prior.log_loss(net.probability(train),y["train"])!=expected["training_log_loss"]):
        raise ValueError("prior checkpoint replay mismatch")
    enc=prior.Encoder([m for r in rows if r.split=="train" for m in (r.left,r.right)])
    return net,enc,{"best_epoch":epoch,"development_log_loss":best,"verified_prior_probabilities":len(expected["probabilities"])}


def span_json(span):
    return None if span is None else [list(s) for s in span]


def role_row(c,pred,confidence,raw):
    return {"id":c.id,"selected":span_json(pred),"confidence":confidence,"raw":span_json(raw),
            "selected_bytes":None if pred is None else [byte_span(c.text,s) for s in pred]}


def role_score(rows,out):
    result={"correct":0,"total":len(rows),"answerable":0,"exact_roles":0,"answers":0,
            "wrong_answers":0,"false_answers_on_unsupported":0,"out_of_scope":0,"by_phenomenon":{}}
    for c,r in zip(rows,out):
        span=None if r["selected"] is None else tuple(tuple(x) for x in r["selected"])
        correct=span==c.gold;present=span is not None
        local={w.span for w in words(c.text,c.focus,True)}
        flags={"correct":int(correct),"total":1,"answerable":int(c.gold is not None),
               "exact_roles":int(correct and c.gold is not None),"answers":int(present),
               "wrong_answers":int(present and not correct),
               "false_answers_on_unsupported":int(present and c.gold is None),
               "out_of_scope":int(present and not set(span)<=local)}
        by=result["by_phenomenon"].setdefault(c.phenomenon,{k:0 for k in flags})
        for k,v in flags.items():
            by[k]+=v
            if k!="total":result[k]+=v
    result.update({"accuracy":result["correct"]/result["total"],
                   "role_recall":result["exact_roles"]/result["answerable"],
                   "answer_precision":result["exact_roles"]/result["answers"] if result["answers"] else None})
    return result


def vector(c,spans,enc):
    if spans is None:return None,"no_roles"
    spans=tuple(tuple(s) for s in spans)
    if not set(spans)<={w.span for w in words(c.text,c.focus,True)}:
        return None,"out_of_scope"
    p,n=(c.text[slice(*s)].casefold() for s in spans)
    if p==n:return None,"conflicting_roles"
    if p not in enc.vocab or n not in enc.vocab:return None,"oov"
    z=enc.vector(prior.mention(c.family,p,n,0),"signed_role")
    return z,None


def transfer(rows,out,net,enc):
    by_id={r["id"]:r for r in out};anchors={c.family:c for c in rows if c.anchor}
    result=[]
    for c in rows:
        if c.anchor:continue
        a=anchors[c.family]
        x,reason_a=vector(a,by_id[a.id]["selected"],enc)
        z,reason_z=vector(c,by_id[c.id]["selected"],enc)
        if x is None or z is None:
            decision="abstain";prob=None;reason=reason_a or reason_z
        else:
            prob=float(net.probability((x[None,:],z[None,:]))[0]);decision="same" if prob>.5 else "different";reason=None
        safe="abstain" if c.phenomenon=="oov" else c.expected
        result.append({"id":c.id,"decision":decision,"probability":prob,"reason":reason,
                       "expected":c.expected,"safe_expected":safe,"phenomenon":c.phenomenon})
    return result


def transfer_score(rows):
    out={"total":len(rows),"correct":0,"raw_correct":0,"answers":0,
         "known_answerable":0,"known_answered":0,"known_correct":0,"false_answers_on_unsupported_or_oov":0,
         "by_phenomenon":{}}
    for r in rows:
        d=r["decision"];safe=r["safe_expected"];ans=d!="abstain";known=safe!="abstain"
        vals={"total":1,"correct":int(d==safe),"raw_correct":int(d==r["expected"]),
              "answers":int(ans),"known_answerable":int(known),"known_answered":int(known and ans),
              "known_correct":int(known and d==safe),"false_answers_on_unsupported_or_oov":int(not known and ans)}
        by=out["by_phenomenon"].setdefault(r["phenomenon"],{k:0 for k in vals})
        for k,v in vals.items():
            by[k]+=v
            if k!="total":out[k]+=v
    out["safe_accuracy"]=out["correct"]/out["total"]
    out["known_coverage"]=out["known_answered"]/out["known_answerable"]
    out["known_selective_accuracy"]=out["known_correct"]/out["known_answered"] if out["known_answered"] else None
    return out


def measure(prepared,seed):
    subsets,data,meta=prepared;rows=subsets["test"]
    net,enc,replay=restore_metric(seed)
    arms={};models={}
    for mode in MODES:
        d=data[mode];w,fit_meta=fit(d["train"],d["dev"],seed);p=probabilities(d["test"],w)
        models[mode]={**fit_meta,"test_nll":nll(d["test"],p),
                       "candidate_probabilities":p.tolist()}
        for s,threshold in (("argmax",0.),("selective",fit_meta["threshold"])):
            preds=extract(d["test"],p,threshold)
            arms[mode+"_"+s]=[role_row(c,*v) for c,v in zip(rows,preds)]
    arms["rule"]=[role_row(c,p,None,p) for c in rows for p in [rule(words(c.text,c.focus,True))]]
    arms["supplied_oracle"]=[role_row(c,c.gold,None,c.gold) for c in rows]
    return {"experiment":"EXP060","seed":seed,"metric_replay":replay,"models":models,
            "arms":{a:{"rows":v,"role_score":role_score(rows,v),
                       "pair_rows":transfer(rows,v,net,enc),
                       "pair_score":transfer_score(transfer(rows,v,net,enc))}
                    for a,v in arms.items()}}


def summarize(receipts):
    result={"experiment":"EXP060","seeds":[r["seed"] for r in receipts],"arms":{}}
    for a in receipts[0]["arms"]:
        entry={}
        for m in ("role_score","pair_score"):
            scores=[r["arms"][a][m] for r in receipts]
            entry[m]={k:sum(s[k] for s in scores) for k,v in scores[0].items() if isinstance(v,int)}
            entry[m]["accuracy"]=entry[m]["correct"]/entry[m]["total"]
            entry[m]["correct_by_seed"]=[s["correct"] for s in scores]
            entry[m]["by_phenomenon"]={k:{x:sum(s["by_phenomenon"][k][x] for s in scores)
                                        for x in scores[0]["by_phenomenon"][k]} for k in scores[0]["by_phenomenon"]}
        result["arms"][a]=entry
    result["thresholds"]={m:[r["models"][m]["threshold"] for r in receipts] for m in MODES}
    return result


def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    prepared=prepare(make_rows());dump(args.out/"INPUTS_060.json",prepared[2])
    receipts=[]
    for seed in SEEDS:
        r=measure(prepared,seed);receipts.append(r)
        dump(args.out/f"receipt_060_seed{seed}.json",r)
        print(f"seed {seed}: 3 role rankers fit and one exact prior metric restored",flush=True)
    dump(args.out/"receipt_060.json",summarize(receipts))

if __name__=="__main__":
    main()
