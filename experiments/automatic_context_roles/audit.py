"""Audit committed raw source spans, probability distributions, metrics and evidence."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np
from fixture import make_rows
from extractor import words,rule,extract,nll
from benchmark import (SEEDS,MODES,prepare,restore_metric,role_row,role_score,
                       transfer,transfer_score,summarize,measure)

HERE=Path(__file__).resolve().parent

def require(condition,message):
    if not condition:raise ValueError(message)

def read_evidence(root=HERE):
    manifest=json.loads((root/"MANIFEST_060.json").read_text())
    names={"INPUTS_060.json.gz","receipt_060.json",*(f"receipt_060_seed{s}.json.gz" for s in SEEDS)}
    require(set(manifest["files"])==names,"unexpected evidence files")
    objects={}
    for name,e in manifest["files"].items():
        b=(root/name).read_bytes()
        require(len(b)==e["bytes"] and hashlib.sha256(b).hexdigest()==e["sha256"],f"packed digest: {name}")
        raw=gzip.decompress(b) if name.endswith(".gz") else b
        require(len(raw)==e["uncompressed_bytes"] and hashlib.sha256(raw).hexdigest()==e["uncompressed_sha256"],f"raw digest: {name}")
        objects[name]=json.loads(raw)
    for name,h in manifest["source_sha256"].items():
        require(hashlib.sha256((HERE.parents[1]/name).read_bytes()).hexdigest()==h,f"source digest: {name}")
    return objects

def audit(root=HERE,refit=False):
    evidence=read_evidence(root)
    prepared=prepare(make_rows());subsets,data,meta=prepared
    require(meta==evidence["INPUTS_060.json.gz"],"input evidence mismatch")
    rows=subsets["test"];receipts=[]
    for seed in SEEDS:
        receipt=evidence[f"receipt_060_seed{seed}.json.gz"];receipts.append(receipt)
        net,enc,replay=restore_metric(seed)
        require(receipt["seed"]==seed and receipt["metric_replay"]==replay,"previous metric replay")
        arms={}
        for mode in MODES:
            d=data[mode]["test"];m=receipt["models"][mode]
            p=np.array(m["candidate_probabilities"])
            require(p.shape==(len(d.x),) and np.isfinite(p).all() and (p>=0).all() and (p<=1).all(),"invalid candidate probabilities")
            require(np.allclose(np.add.reduceat(p,d.starts),1.,rtol=0,atol=1e-12),"group normalization")
            require(nll(d,p)==m["test_nll"],"test NLL")
            require(m["threshold"] in (0.,.35,.50,.65,.80),"threshold")
            for name,t in (("argmax",0.),("selective",m["threshold"])):
                arms[mode+"_"+name]=[role_row(c,*v) for c,v in zip(rows,extract(d,p,t))]
        arms["rule"]=[role_row(c,p,None,p) for c in rows for p in [rule(words(c.text,c.focus,True))]]
        arms["supplied_oracle"]=[role_row(c,c.gold,None,c.gold) for c in rows]
        require(set(arms)==set(receipt["arms"]),"arm set")
        for a,pred in arms.items():
            r=receipt["arms"][a];pairs=transfer(rows,pred,net,enc)
            require(r["rows"]==pred and r["role_score"]==role_score(rows,pred),f"role rows: {seed}/{a}")
            require(r["pair_rows"]==pairs and r["pair_score"]==transfer_score(pairs),f"pair rows: {seed}/{a}")
        if refit:require(measure(prepared,seed)==receipt,f"complete refit: {seed}")
    require(summarize(receipts)==evidence["receipt_060.json"],"summary mismatch")
    return {"seeds":len(SEEDS),"arms":len(arms),"role_rows":len(SEEDS)*len(arms)*len(rows),
            "pair_rows":len(SEEDS)*len(arms)*(len(rows)-12),"refit":refit}

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--refit",action="store_true")
    args=parser.parse_args();print(json.dumps(audit(refit=args.refit),sort_keys=True))
