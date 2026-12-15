"""Exploratory exact feature-vector collisions; not a new model or test tuning."""
from collections import Counter,defaultdict
import argparse
import json
from pathlib import Path
from features import VIEWS
from benchmark import dump


def diagnose(meta):
    groups=defaultdict(list)
    for i,row in enumerate(meta["test_rows"]):
        vector=tuple(x for v in VIEWS for x in meta["test_features"][v][i])
        groups[vector].append({"id":row["id"],"same":row["same"],"family":row["family"]})
    contradictory=[]
    correct_upper=0
    for vector,rows in groups.items():
        labels=Counter(r["same"] for r in rows)
        correct_upper+=max(labels.values())
        if len(labels)>1:
            contradictory.append({"vector":list(vector),"rows":rows,
                                  "unavoidable_errors":len(rows)-max(labels.values())})
    return {"experiment":"EXP057","analysis":"post-hoc exact scalar feature vector collision bound",
            "unique_test_rows":len(meta["test_rows"]),"distinct_vectors":len(groups),
            "mixed_label_vectors":len(contradictory),
            "rows_in_mixed_vectors":sum(len(g["rows"]) for g in contradictory),
            "deterministic_max_correct":correct_upper,
            "unavoidable_errors":len(meta["test_rows"])-correct_upper,
            "mixed_groups":contradictory,
            "scope":"oracle upper bound for deterministic prediction using exactly the archived features; not a deployable accuracy or claim about other representations"}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--receipt",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    dump(a.out,diagnose(json.loads(a.receipt.read_text())["metadata"]))
