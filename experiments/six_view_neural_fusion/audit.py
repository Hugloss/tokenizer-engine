"""Check frozen source/receipt digests, row metrics, and optionally re-fit all arms."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from benchmark import ARMS, SEEDS, prepare, measure, summarize, score, paired, dump
from fixture import make_rows

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_digests(root, manifest):
    for group in ("source_sha256", "receipt_sha256"):
        for path, digest in manifest[group].items():
            if sha(root / path) != digest:
                raise ValueError(f"mismatched {group}: {path}")


def verify_receipt(receipt, prepared):
    if set(receipt["tasks"]) != set(prepared) or receipt["seed"] not in SEEDS:
        raise ValueError("unexpected task or seed")
    for task, result in receipt["tasks"].items():
        _, y, _, metadata = prepared[task]
        if result["metadata"] != metadata or set(result["arms"]) != set(ARMS):
            raise ValueError("metadata/arms mismatch")
        prob_by_arm = {}
        for arm, a in result["arms"].items():
            mask, linear = ARMS[arm]
            if a["mask"] != list(mask) or a["linear"] != linear or not 1 <= a["best_epoch"] <= 120:
                raise ValueError("invalid arm or checkpoint")
            p = np.array(a["probabilities"])
            if (p.shape != (len(y["test"]), len(metadata["classes"])) or
                not np.isfinite(p).all() or (p < 0).any() or (p > 1).any() or
                not np.allclose(p.sum(axis=1), 1, atol=1e-10, rtol=0)):
                raise ValueError("invalid probability receipt")
            if p.argmax(axis=1).tolist() != a["prediction_indices"]:
                raise ValueError("prediction index mismatch")
            observed = score(p, y["test"], metadata["test_rows"])
            for key, value in observed.items():
                if key != "log_loss" and a["test"][key] != value:
                    raise ValueError("metric mismatch")
            # Full-precision NLL is authoritative; rounded decimals near zero
            # can amplify loss errors. Exact replay below checks original loss.
            for key in ("training_log_loss","development_log_loss"):
                if not np.isfinite(a[key]) or a[key] < 0:
                    raise ValueError("impossible loss")
            if not np.isfinite(a["test"]["log_loss"]) or a["test"]["log_loss"] < 0:
                raise ValueError("impossible test loss")
            prob_by_arm[arm] = p
        for arm,p in prob_by_arm.items():
            if arm == "bpe_only":
                continue
            base = "bpe_only" if arm == "full" else "full"
            if paired(p,prob_by_arm[base],y["test"]) != result["arms"][arm]["paired_vs_"+base]:
                raise ValueError("paired counts mismatch")


def audit(replay=False):
    manifest = json.loads((HERE/"VERIFICATION_056.json").read_text())
    verify_digests(ROOT, manifest)
    prepared = prepare(make_rows())
    receipts = []
    for seed in SEEDS:
        receipt = json.loads((HERE/f"receipt_056_seed{seed}.json").read_text())
        if receipt["seed"] != seed:
            raise ValueError("seed mismatch")
        verify_receipt(receipt, prepared)
        if replay and measure(prepared, seed) != receipt:
            raise ValueError(f"full numerical replay mismatch: {seed}")
        receipts.append(receipt)
    if summarize(receipts) != json.loads((HERE/"receipt_056.json").read_text()):
        raise ValueError("summary mismatch")
    return len(receipts) * len(prepared) * len(ARMS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    print(f"{audit(args.replay)} arm fits audited; exact refit={args.replay}")
