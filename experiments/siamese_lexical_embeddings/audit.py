"""Bind fresh and legacy inputs, receipts and optionally exact model refit."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from benchmark import ARMS,SEEDS,EVAL,prepare,measure,summarize,score,paired,guard,predictions
from fixture import make_rows,legacy_rows

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def verify_digests(root,manifest):
    for group in ("source_sha256","receipt_sha256"):
        for path,digest in manifest[group].items():
            if hashlib.sha256((root/path).read_bytes()).hexdigest()!=digest:
                raise ValueError(f"{group} mismatch: {path}")


def verify_receipt(r,prepared):
    _,y,meta=prepared
    if r["seed"] not in SEEDS or set(r["arms"])!=set(ARMS)|{"guarded_rich"}:
        raise ValueError("unexpected seed/arm")
    probs={s:{} for s in EVAL}
    for arm,a in r["arms"].items():
        if set(a["evaluations"])!=set(EVAL):
            raise ValueError("missing evaluation")
        if arm!="guarded_rich":
            kind,mask=ARMS[arm]
            if a["kind"]!=kind or a["mask"]!=list(mask) or not 1<=a["best_epoch"]<=120:
                raise ValueError("invalid arm or checkpoint")
            if not all(np.isfinite(a[k]) and a[k]>=0 for k in ("train_log_loss","development_log_loss")):
                raise ValueError("invalid loss")
            if not 0<a["parameters"]["active"]<=a["parameters"]["stored"]:
                raise ValueError("invalid parameter counts")
        for s in EVAL:
            e=a["evaluations"][s];p=np.array(e["probabilities"])
            if (p.shape!=(len(y[s]),2) or not np.isfinite(p).all() or
                (p<0).any() or (p>1).any() or not np.allclose(p.sum(axis=1),1)):
                raise ValueError("invalid probability")
            if predictions(p).tolist()!=e["predictions"] or score(p,y[s],meta["evaluations"][s]["rows"])!=e["score"]:
                raise ValueError("row metric mismatch")
            probs[s][arm]=p
    for s,arms in probs.items():
        p=guard(arms["rich"],meta["evaluations"][s]["rows"])
        if not np.array_equal(p,arms["guarded_rich"]):
            raise ValueError("guard mismatch")
        if r["arms"]["guarded_rich"]["evaluations"][s]["overrides"]!=int((predictions(p)!=predictions(arms["rich"])).sum()):
            raise ValueError("guard count mismatch")
        for arm,p in arms.items():
            for base in ("scalar","prior_fixed"):
                if arm!=base and r["arms"][arm]["evaluations"][s]["paired_vs_"+base]!=paired(p,arms[base],y[s]):
                    raise ValueError("paired counts mismatch")


def audit(replay=False):
    manifest=json.loads((HERE/"VERIFICATION_058.json").read_text())
    verify_digests(ROOT,manifest)
    prepared=prepare(make_rows(),legacy_rows())
    if prepared[2]!=json.loads((HERE/"INPUTS_058.json").read_text()):
        raise ValueError("input/coverage/collision metadata mismatch")
    receipts=[]
    for seed in SEEDS:
        r=json.loads((HERE/f"receipt_058_seed{seed}.json").read_text())
        if r["seed"]!=seed:
            raise ValueError("seed mismatch")
        verify_receipt(r,prepared)
        if replay and measure(prepared,seed)!=r:
            raise ValueError("exact replay failed")
        receipts.append(r)
    if summarize(receipts)!=json.loads((HERE/"receipt_058.json").read_text()):
        raise ValueError("summary mismatch")
    return len(SEEDS)*len(ARMS)


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--replay",action="store_true")
    args=parser.parse_args()
    print(f"{audit(args.replay)} fits audited; exact refit={args.replay}")
