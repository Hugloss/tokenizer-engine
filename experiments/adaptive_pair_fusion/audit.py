"""Verify immutable source/receipts, predictions, masks, comparisons and optional exact refit."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from benchmark import ARMS,SEEDS,prepare,measure,summarize,score,paired,guard,predictions
from fixture import make_rows
from collision import diagnose

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def verify_digests(root,manifest):
    for group in ("source_sha256","receipt_sha256"):
        for path,digest in manifest[group].items():
            if hashlib.sha256((root/path).read_bytes()).hexdigest()!=digest:
                raise ValueError(f"{group} mismatch: {path}")


def verify_receipt(r,prepared):
    _,_,y,meta=prepared
    if r["metadata"]!=meta or r["seed"] not in SEEDS or set(r["arms"])!=set(ARMS)|{"guarded_gate"}:
        raise ValueError("metadata/arms mismatch")
    p={}
    for name,a in r["arms"].items():
        probs=np.array(a["probabilities"])
        if probs.shape!=(len(y["test"]),2) or not np.isfinite(probs).all() or (probs<0).any() or (probs>1).any() or not np.allclose(probs.sum(axis=1),1):
            raise ValueError("invalid probability")
        if predictions(probs).tolist()!=a["predictions"] or score(probs,y["test"],meta["test_rows"])!=a["test"]:
            raise ValueError("prediction/metric mismatch")
        if name!="guarded_gate":
            kind,mask=ARMS[name]
            if a["kind"]!=kind or a["mask"]!=list(mask) or not 1<=a["best_epoch"]<=120:
                raise ValueError("invalid arm or checkpoint")
            if not all(np.isfinite(a[k]) and a[k]>=0 for k in ("train_log_loss","development_log_loss")):
                raise ValueError("invalid training loss")
            if kind=="gate":
                w=np.array(a["weights"])
                if (w.shape!=(len(y["test"]),6) or not np.isfinite(w).all() or
                    (w<0).any() or (w>1).any() or
                    not np.allclose(w.sum(axis=1),1) or
                    any((w[:,i]!=0).any() for i,on in enumerate(mask) if not on)):
                    raise ValueError("invalid gate weights")
            elif a["weights"] is not None:
                raise ValueError("unexpected gate weights")
        p[name]=probs
    if r["arms"]["gate"]["parameters"]!=r["arms"]["residual"]["parameters"]:
        raise ValueError("unmatched control")
    if not np.array_equal(guard(p["gate"],meta["test_rows"]),p["guarded_gate"]):
        raise ValueError("guard mismatch")
    if r["arms"]["guarded_gate"]["overrides"]!=int((predictions(p["gate"])!=predictions(p["guarded_gate"])).sum()):
        raise ValueError("guard count mismatch")
    for name,prob in p.items():
        for base in ("fixed","gate"):
            if name!=base and r["arms"][name]["paired_vs_"+base]!=paired(prob,p[base],y["test"]):
                raise ValueError("paired counts mismatch")


def audit(replay=False):
    manifest=json.loads((HERE/"VERIFICATION_057.json").read_text())
    verify_digests(ROOT,manifest)
    prepared=prepare(make_rows());receipts=[]
    for seed in SEEDS:
        r=json.loads((HERE/f"receipt_057_seed{seed}.json").read_text())
        if r["seed"]!=seed:
            raise ValueError("seed mismatch")
        verify_receipt(r,prepared)
        if replay and measure(prepared,seed)!=r:
            raise ValueError("exact replay failed")
        receipts.append(r)
    if summarize(receipts)!=json.loads((HERE/"receipt_057.json").read_text()):
        raise ValueError("summary mismatch")
    if diagnose(receipts[0]["metadata"])!=json.loads((HERE/"COLLISION_ANALYSIS_057.json").read_text()):
        raise ValueError("collision bound mismatch")
    return len(SEEDS)*len(ARMS)


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--replay",action="store_true")
    args=parser.parse_args()
    print(f"{audit(args.replay)} fits audited; exact refit={args.replay}")
