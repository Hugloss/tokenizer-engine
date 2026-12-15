"""Frozen experimental training, scoring and row-level receipts."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np
from features import Input, VIEWS, SixViewFeatures, normalize
from fixture import make_rows, make_lexicon
from model import fit, nll

SEEDS = (0, 17, 123)
SPLITS = ("train", "dev", "test")
ALL = (True,) * 6
ARMS = {"bpe_only": ((True,) + (False,) * 5, False),
        "full": (ALL, False),
        **{"minus_" + view: (tuple(i != j for i in range(6)), False)
           for j, view in enumerate(VIEWS)},
        "linear_all": (ALL, True)}


def check_splits(rows):
    if len({r.id for r in rows}) != len(rows):
        raise ValueError("duplicate IDs")
    sets = defaultdict(set)
    sequences = set()
    for r in rows:
        Input(r.tokens, r.focus)
        if r.split not in SPLITS:
            raise ValueError("invalid split")
        seq = tuple((t.kind, normalize(t)) for t in r.tokens)
        key = (r.task, seq)
        if key in sequences:
            raise ValueError("duplicate typed sequence")
        sequences.add(key)
        sets[(r.task, tuple(sorted(set(seq))))].add(r.split)
    if any(len(s) != 1 for s in sets.values()):
        raise ValueError("token-set overlap across splits")
    for task in sorted({r.task for r in rows}):
        supports = [{r.label for r in rows if r.task == task and r.split == s} for s in SPLITS]
        if not supports[0] or any(s != supports[0] for s in supports):
            raise ValueError("class support mismatch")


def prepare(rows):
    check_splits(rows)
    prepared = {}
    for task in sorted({r.task for r in rows}):
        subsets = {s: [r for r in rows if r.task == task and r.split == s] for s in SPLITS}
        inputs = {s: tuple(Input(r.tokens, r.focus) for r in subset)
                  for s, subset in subsets.items()}
        labels = sorted({r.label for r in subsets["train"]})
        y = {s: np.array([labels.index(r.label) for r in subsets[s]], dtype=np.int64)
             for s in SPLITS}
        encoder = SixViewFeatures(inputs["train"], make_lexicon())
        x = {s: encoder.transform(inputs[s]) for s in SPLITS}
        meta = {"classes": labels, "dimensions": dict(zip(VIEWS, encoder.dims)),
                "bpe_merges": len(encoder.bpe.merges),
                "split_support": {s: dict(sorted(Counter(r.label for r in subsets[s]).items()))
                                  for s in SPLITS},
                "zero_feature_rows": {s: {v: int((a == 0).all(axis=1).sum())
                                          for v, a in zip(VIEWS, x[s])} for s in SPLITS},
                "test_rows": [{"id": r.id, "label": r.label, "phenomenon": r.phenomenon,
                               "focus": r.focus, "tokens": [[t.kind,t.surface] for t in r.tokens]}
                              for r in subsets["test"]]}
        prepared[task] = (x, y, encoder.dims, meta)
    return prepared


def score(probs, y, rows):
    pred = probs.argmax(axis=1)
    right = pred == y
    by_phen = {}
    for i, row in enumerate(rows):
        tally = by_phen.setdefault(row["phenomenon"], {"correct": 0, "total": 0})
        tally["total"] += 1
        tally["correct"] += int(right[i])
    return {"correct": int(right.sum()), "total": len(y), "accuracy": float(right.mean()),
            "macro_accuracy": float(np.mean([right[y == label].mean() for label in sorted(set(y))])),
            "log_loss": nll(probs, y), "phenomena": by_phen}


def paired(new, baseline, y):
    a, b = new.argmax(axis=1) == y, baseline.argmax(axis=1) == y
    return {"corrected": int((a & ~b).sum()), "regressed": int((b & ~a).sum()),
            "both_correct": int((a & b).sum()), "both_wrong": int((~a & ~b).sum())}


def measure(prepared, seed):
    result = {"experiment": "EXP056", "seed": seed, "probability_decimals": 12, "tasks": {}}
    for task, (x, y, dims, meta) in prepared.items():
        labels = meta["classes"]
        arms = {}
        predictions = {}
        for arm, (mask, linear) in ARMS.items():
            trained = fit(x["train"], y["train"], x["dev"], y["dev"], x["test"],
                          dims, len(labels), seed, mask, linear=linear)
            probs = trained.probabilities
            if not np.isfinite(probs).all() or not np.allclose(probs.sum(axis=1), 1):
                raise ValueError("invalid probabilities")
            predictions[arm] = probs
            arms[arm] = {"mask": list(mask), "linear": linear,
                         "best_epoch": trained.best_epoch, "development_log_loss": trained.dev_loss,
                         "training_log_loss": trained.train_loss,
                         "stored_parameters": trained.stored_parameters,
                         "active_parameters": trained.active_parameters,
                         "test": score(probs, y["test"], meta["test_rows"]),
                         # Positional order aligned exactly with test_rows and classes.
                         "prediction_indices": probs.argmax(axis=1).tolist(),
                         "probabilities": np.round(probs, 12).tolist()}
        for arm in arms:
            base = "bpe_only" if arm == "full" else "full"
            if arm != "bpe_only":
                arms[arm]["paired_vs_" + base] = paired(predictions[arm], predictions[base], y["test"])
        result["tasks"][task] = {"metadata": meta, "arms": arms}
    return result


def summarize(receipts):
    result = {"experiment": "EXP056", "seeds": [r["seed"] for r in receipts], "tasks": {}}
    for task in receipts[0]["tasks"]:
        by_arm = {}
        for arm in ARMS:
            values = [r["tasks"][task]["arms"][arm] for r in receipts]
            acc = [a["test"]["accuracy"] for a in values]
            ll = [a["test"]["log_loss"] for a in values]
            by_arm[arm] = {"mean_accuracy": sum(acc)/len(acc), "min_accuracy": min(acc),
                           "max_accuracy": max(acc), "mean_log_loss": sum(ll)/len(ll),
                           "correct_by_seed": [a["test"]["correct"] for a in values],
                           "test_per_seed": values[0]["test"]["total"],
                           "active_parameters": values[0]["active_parameters"],
                           "stored_parameters": values[0]["stored_parameters"],
                           "phenomena": {name: {
                               "correct": sum(a["test"]["phenomena"][name]["correct"] for a in values),
                               "total": sum(a["test"]["phenomena"][name]["total"] for a in values)}
                               for name in values[0]["test"]["phenomena"]}}
            for key in values[0]:
                if key.startswith("paired_vs_"):
                    by_arm[arm][key] = {k: sum(a[key][k] for a in values) for k in values[0][key]}
        result["tasks"][task] = by_arm
    return result


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n",
                    encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    prepared = prepare(make_rows())
    receipts = []
    for seed in SEEDS:
        r = measure(prepared, seed)
        dump(args.out / f"receipt_056_seed{seed}.json", r)
        receipts.append(r)
        print(f"seed {seed}: {len(ARMS)*len(prepared)} fits", flush=True)
    dump(args.out / "receipt_056.json", summarize(receipts))


if __name__ == "__main__":
    main()
