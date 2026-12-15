"""Archived input/receipt verification and exact numerical replay."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np
from experiment import ARMS,SEEDS,FOCI,prepare,make_rows,measure,summarize,score,paired,log_loss

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def verify_digests(root,manifest):
    for group in ("source_sha256","receipt_sha256"):
        for path,h in manifest[group].items():
            if hashlib.sha256((root/path).read_bytes()).hexdigest()!=h:
                raise ValueError(f"{group} mismatch: {path}")


def check_prior_focus():
    old=json.loads((ROOT/"experiments/adaptive_pair_fusion/receipt_057_seed0.json").read_text())["metadata"]["test_rows"]
    new=json.loads((ROOT/"experiments/siamese_lexical_embeddings/INPUTS_058.json").read_text())["evaluations"]["test"]["rows"]
    prior={w["surface"].casefold() for row in old+new if row["cohort"]=="context" for w in row["left"]["focus"]}
    if set(FOCI)&prior:
        raise ValueError("prior held-out context focus overlap")


def verify_receipt(r,prepared):
    x,y,meta=prepared
    if r["seed"] not in SEEDS or set(r["arms"])!=set(ARMS)|{"exact_signed_overlap"}:
        raise ValueError("invalid arm/seed")
    pred={}
    for arm,a in r["arms"].items():
        if arm=="exact_signed_overlap":
            u,v=x["signed_role"]["test"]
            dec=((u*v).sum(axis=1)>0).astype(int)
            expected=score(dec,y["test"],meta["test_rows"])
        else:
            p=np.array(a["probabilities"])
            if p.shape!=(len(y["test"]),) or not np.isfinite(p).all() or (p<0).any() or (p>1).any():
                raise ValueError("invalid probability")
            if a["parameters"]!=2*len(meta["vocabulary"])*8+1 or not 1<=a["best_epoch"]<=120:
                raise ValueError("invalid count/checkpoint")
            dec=(p>.5).astype(int)
            expected={**score(dec,y["test"],meta["test_rows"]),"log_loss":log_loss(p,y["test"])}
        if dec.tolist()!=a["predictions"] or expected!=a["test"]:
            raise ValueError("row metric mismatch")
        pred[arm]=dec
    for arm,dec in pred.items():
        if arm!="bag" and r["arms"][arm]["paired_vs_bag"]!=paired(dec,pred["bag"],y["test"]):
            raise ValueError("paired counts mismatch")


def audit(replay=False):
    manifest=json.loads((HERE/"VERIFICATION_059.json").read_text())
    verify_digests(ROOT,manifest);check_prior_focus()
    raw=gzip.decompress((HERE/"INPUTS_059.json.gz").read_bytes())
    if hashlib.sha256(raw).hexdigest()!=manifest["uncompressed_inputs_sha256"]:
        raise ValueError("uncompressed input mismatch")
    prepared=prepare(make_rows())
    if prepared[2]!=json.loads(raw):
        raise ValueError("input/collision mismatch")
    receipts=[]
    for seed in SEEDS:
        r=json.loads((HERE/f"receipt_059_seed{seed}.json").read_text())
        if r["seed"]!=seed:
            raise ValueError("seed mismatch")
        verify_receipt(r,prepared)
        if replay and measure(prepared,seed)!=r:
            raise ValueError("refit mismatch")
        receipts.append(r)
    if summarize(receipts)!=json.loads((HERE/"receipt_059.json").read_text()):
        raise ValueError("summary mismatch")
    return len(SEEDS)*len(ARMS)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--replay",action="store_true");a=p.parse_args()
    print(f"{audit(a.replay)} fits audited; exact refit={a.replay}")
