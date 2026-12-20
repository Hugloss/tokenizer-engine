"""Run from repository root with PYTHONPATH=src python -m experiments.cross_layer_noisy_recovery.run_pilot."""
import json
from dataclasses import asdict
from pathlib import Path
from hashlib import sha256
from tokenizer_engine.compounds import CompoundTokenizer
from .baselines import predict
from .compound_matching import predict_compound
from .evaluate import evaluate
from .polarity_matching import predict_polar
from .inflection import ReviewedHeadForms
from .relationship_matching import predict_relationship

ROOT = Path(__file__).parent

def run():
    names = ("pilot.json", "candidates.json", "pilot_lexicon.json", "relationship_cues.json")
    raw = {name: (ROOT / name).read_bytes() for name in names}
    rows = json.loads(raw[names[0]])["rows"]
    labels = json.loads(raw[names[1]])["labels"]
    lexicon = json.loads(raw[names[2]])
    cues = json.loads(raw[names[3]])
    splitter = CompoundTokenizer(dict.fromkeys(lexicon["words"], lexicon["frequency"]))
    forms = ReviewedHeadForms(lexicon["head_forms"])
    if any(row["split"] not in ("dev", "holdout") for row in rows):
        raise ValueError("unexpected cohort")
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("duplicate fixture IDs across cohorts")
    if ({row["family"] for row in rows if row["split"] == "dev"} &
            {row["family"] for row in rows if row["split"] == "holdout"}):
        raise ValueError("lexical family leakage")
    results = {}
    for method in ("abstain", "word", "trigram", "components", "heads", "inflected_heads", "polar_control", "polar", "relationship_unbound", "relationship_bound", "relationship_recovery", "relationship_agreement", "relationship_conflict_guard"):
        if method in ("abstain", "word", "trigram"):
            def model(source, candidates):
                return predict(source.text, candidates, method)
        elif method in ("polar", "polar_control"):
            def model(source, candidates):
                return predict_polar(source, candidates, splitter, head_forms=forms,
                                     ignore_polarity=method == "polar_control")
        elif method in ("relationship_unbound", "relationship_bound",
                        "relationship_recovery", "relationship_agreement",
                        "relationship_conflict_guard"):
            def model(source, candidates):
                return predict_relationship(source, candidates, cues,
                    lambda s, c: predict_polar(s, c, splitter, head_forms=forms),
                    bound=method != "relationship_unbound",
                    policy={"relationship_recovery": "recovery",
                            "relationship_agreement": "agreement",
                            "relationship_conflict_guard": "conflict_guard"}.get(method, "override"))
        else:
            def model(source, candidates):
                return predict_compound(source, candidates, splitter,
                                        head_forms=forms, mode=method)
        results[method] = {}
        for split in ("dev", "holdout"):
            cohort = [row for row in rows if row["split"] == split]
            metrics, predictions = evaluate(cohort, labels, model)
            results[method][split] = {
                "metrics": asdict(metrics), "selective_risk": metrics.selective_risk,
                "rows": [{"id": row["id"], "gold": row["label"],
                          "prediction": predictions[row["id"]]} for row in cohort]}
    return {"qualification": "Nonblind authored diagnostic, not EXP055 A–G replay",
            "input_sha256": {name: sha256(value).hexdigest() for name, value in raw.items()},
            "results": results}

if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, sort_keys=True, indent=2))
