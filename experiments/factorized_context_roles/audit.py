"""Audit source identity, original receipts, probabilities and per-row decisions."""
import argparse,hashlib,json,lzma
from pathlib import Path
from cases import ROOT
from runner import (HERE,SEEDS,MODES,prepare,frozen_fit,reconstruct_arms,evaluate,
                    restore_metric,measure,summarize)

def require(condition,message):
    if not condition:raise ValueError(message)

def read_evidence(root=HERE):
    manifest=json.loads((root/"MANIFEST_061.json").read_text())
    names={"INPUTS_061.json.xz","receipt_061.json",*(f"receipt_061_seed{s}.json.xz" for s in SEEDS)}
    require(set(manifest["files"])==names,"unexpected evidence files")
    objects={}
    for name,e in manifest["files"].items():
        b=(root/name).read_bytes()
        require(len(b)==e["bytes"] and hashlib.sha256(b).hexdigest()==e["sha256"],f"packed digest: {name}")
        raw=lzma.decompress(b) if name.endswith(".xz") else b
        require(len(raw)==e["uncompressed_bytes"] and hashlib.sha256(raw).hexdigest()==e["uncompressed_sha256"],f"raw digest: {name}")
        objects[name]=json.loads(raw)
    for name,h in manifest["source_sha256"].items():
        require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,f"source digest: {name}")
    return objects

def audit(root=HERE,refit=False):
    ev=read_evidence(root)
    prepared=prepare();groups,data,olddata,meta=prepared
    require(meta==ev["INPUTS_061.json.xz"],"input evidence mismatch")
    receipts=[];rows=groups["test"]
    for seed in SEEDS:
        r=ev[f"receipt_061_seed{seed}.json.xz"];receipts.append(r)
        require(r["seed"]==seed and r["experiment"]=="EXP061","receipt identity")
        require(set(r["models"])==set((*MODES,"frozen")),"model set")
        net,enc,replay=restore_metric(seed)
        require(r["metric_replay"]==replay,"previous metric mismatch")
        arms=reconstruct_arms(rows,data,r["models"])
        require(evaluate(rows,arms,net,enc)==r["arms"],"row or metric mismatch")
        if refit:require(measure(prepared,seed)==r,f"complete refit: {seed}")
    require(summarize(receipts)==ev["receipt_061.json"],"summary mismatch")
    return {"seeds":len(SEEDS),"arms":len(arms),"role_rows":len(SEEDS)*len(arms)*len(rows),
            "pair_rows":len(SEEDS)*len(arms)*(len(rows)-12),"refit":refit}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--refit",action="store_true")
    print(json.dumps(audit(refit=p.parse_args().refit),sort_keys=True))
