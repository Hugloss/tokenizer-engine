"""Viewed-fixture regression comparison, not fresh EXP062 evidence."""
import json
import numpy as np
from benchmark import FAMILIES, rows, validate
from lexical_views import LexicalRelations
from fusion import Fusion
from coverage_fusion import CoverageFusion
from soft_fusion import SoftCoverageFusion
from dropout_fusion import DropoutFusion

def run():
    validate()
    relations = LexicalRelations([group for _,p,q,n,m in FAMILIES["train"]
                                 for group in ((p,q),(n,m))])
    train = list(rows("train"))
    x,y = [r[1] for r in train],[r[2] for r in train]
    models = {
        "character": Fusion(relations,("character",)),
        "lexical": Fusion(relations,("lexical",)),
        "combined": Fusion(relations),
        "hard": CoverageFusion(relations),
        "soft": SoftCoverageFusion(relations),
        "dropout": DropoutFusion(relations),
    }
    result = {}
    for name,model in models.items():
        model.fit(x,y)
        result[name] = {}
        for split in ("train","dev","test"):
            data = list(rows(split))
            pairs = [r[1] for r in data]
            labels = np.asarray([r[2] for r in data])
            p = model.probabilities(pairs)
            if p.shape != labels.shape or not np.isfinite(p).all() or np.any((p<0)|(p>1)):
                raise AssertionError("invalid probabilities")
            np.testing.assert_allclose(p,model.probabilities([(b,a) for a,b in pairs]),rtol=0,atol=1e-12)
            result[name][split] = {
                "correct": int(((p>=.5)==labels).sum()),
                "total": len(labels),
                "brier": float(np.mean((p-labels)**2)),
                "by_kind": {kind: {"correct": int(sum((v>=.5)==r[2] for r,v in zip(data,p) if r[3]==kind)),
                                  "total": sum(r[3]==kind for r in data)}
                            for kind in ("identity","variant")},
                "rows": [{"family":r[0],"kind":r[3],"pair":r[1],"label":r[2],"probability":float(v),
                          "lexical_features":list(relations.signed(*r[1]))}
                         for r,v in zip(data,p)],
            }
    for split in ("dev","test"):
        baseline = result["character"][split]["rows"]
        if any(any(r["lexical_features"]) for r in baseline):
            raise AssertionError("unexpected held-out lexical coverage")
        for arm in ("hard","soft"):
            np.testing.assert_array_equal([r["probability"] for r in baseline],
                [r["probability"] for r in result[arm][split]["rows"]])
    return result

if __name__ == "__main__":
    first = json.dumps(run(),sort_keys=True,allow_nan=False)
    second = json.dumps(run(),sort_keys=True,allow_nan=False)
    if first != second:
        raise AssertionError("replay mismatch")
    print(first)
