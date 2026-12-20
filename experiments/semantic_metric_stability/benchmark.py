"""Small authored diagnostic, not the full preregistered EXP062 benchmark."""
from classifier import fit, probabilities
import numpy as np

# Stipulated cue relationships, not dictionary synonym annotations.
FAMILIES = {
    "train": [
        ("travel", "resa", "färd", "renovering", "ombyggnad"),
        ("music", "musik", "sång", "motor", "maskin"),
        ("food", "mat", "måltid", "dator", "processor"),
    ],
    "dev": [
        ("forest", "skog", "skogsmark", "sjö", "insjö"),
        ("building", "byggnad", "hus", "målning", "färg"),
    ],
    "test": [
        ("brakes", "broms", "bromsning", "styrning", "styrsystem"),
        ("retail", "handel", "försäljning", "reparation", "lagning"),
        ("plants", "växt", "planta", "metall", "stål"),
    ],
}

def rows(split):
    for family, p, p2, n, n2 in FAMILIES[split]:
        a, b = (p,n), (p2,n2)
        for left,right,label,kind in [
            (a,a,1,"identity"), (a,a[::-1],0,"identity"),
            (a,b,1,"variant"), (a,b[::-1],0,"variant"),
        ]:
            yield family, (left,right), label, kind

def validate():
    seen_families, seen_words = set(), set()
    for families in FAMILIES.values():
        names = {r[0] for r in families}
        words = {w.casefold() for r in families for w in r[1:]}
        if names & seen_families or words & seen_words:
            raise ValueError("cross-split overlap")
        seen_families.update(names)
        seen_words.update(words)

def evaluate(model, split):
    data = list(rows(split))
    y = np.array([r[2] for r in data])
    p = probabilities(model,[r[1] for r in data])
    correct = (p >= .5) == y
    return {"correct": int(correct.sum()), "total": len(y),
            "brier": float(np.mean((p-y)**2)),
            "by_kind": {k: {"correct": int(sum(c for c,r in zip(correct,data) if r[3]==k)),
                           "total": sum(r[3]==k for r in data)}
                        for k in ("identity","variant")}}

def run():
    validate()
    train = list(rows("train"))
    model = fit([r[1] for r in train],[r[2] for r in train])
    return {s:evaluate(model,s) for s in ("train","dev","test")}

if __name__ == "__main__":
    import json
    print(json.dumps(run(),sort_keys=True,indent=2))
