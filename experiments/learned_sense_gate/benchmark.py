"""WSD002 deterministic toy evidence-family training and held-out comparisons."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import lzma

from fixture import SENSES, SEED, SIZE, cases
from tokenizer_engine.learned_gate import (
    LabeledSignals, equal_family_reference, fit_family_model, tune_validation,
)


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCES = (
    "src/tokenizer_engine/learned_gate.py",
    "experiments/learned_sense_gate/fixture.py",
    "experiments/learned_sense_gate/benchmark.py",
)


def _rows(split):
    return tuple(LabeledSignals(c.case_id, c.split, c.gold, c.signals)
                 for c in cases(split))


def _summarize(rows):
    n = len(rows)
    selected = [r for r in rows if r["choice"] is not None]
    unsafe = sum(r["choice"] != r["gold"] for r in selected)
    true_correct = sum(r["choice"] == r["gold"] for r in selected)
    return {
        "n": n, "selected": len(selected), "abstained": n - len(selected),
        "unsafe": unsafe, "correct_selected": true_correct,
        "correct_decisions": sum(r["choice"] == r["gold"] for r in rows),
        "ambiguous": sum(r["gold"] is None for r in rows),
        "ambiguous_selected": sum(r["gold"] is None for r in selected),
        "coverage": len(selected) / n,
        "observed_unsafe_rate": unsafe / len(selected) if selected else None,
        "selective_accuracy": true_correct / len(selected) if selected else None,
    }


def run():
    train, validation = _rows("train"), _rows("validation")
    trained = fit_family_model(train, SENSES, steps=300, learning_rate=0.5, l2=0.1)
    baseline = equal_family_reference(SENSES, trained.families)
    models = {"equal_family": baseline, "learned_family": trained}
    policies = {name: tune_validation(model, validation, max_unsafe_rate=0.15,
                                      min_selected=10, min_families=2)
                for name, model in models.items()}
    outputs = []
    metrics = {}
    for name, model in models.items():
        metrics[name] = {}
        policy = policies[name]
        for split in ("validation", "test", "shift"):
            segment = []
            for row in _rows(split):
                decision = model.select(row.signals, policy)
                item = {
                    "case_id": row.case_id,
                    "split": split,
                    "arm": name,
                    "gold": row.gold,
                    "choice": decision.choice,
                    "reason": decision.reason,
                    "scores": list(decision.prediction.scores),
                    "families": list(decision.prediction.active_families),
                }
                segment.append(item)
                outputs.append(item)
            metrics[name][split] = _summarize(segment)
    return {
        "study": "WSD002",
        "protocol_git_blob_sha1": "f9a0543d9a1dfa0ef8ebe1a50d707e6836a751fc",
        "kind": "fictional_numerical_not_swedish_WSD",
        "source_sha256": {src: hashlib.sha256((ROOT / src).read_bytes()).hexdigest()
                          for src in SOURCES},
        "seeds": SEED, "cohort_sizes": SIZE,
        "model": asdict(trained),
        "policies": {key: asdict(value) for key, value in policies.items()},
        "metrics": metrics,
        "rows": outputs,
    }


def canonical(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def write(path):
    data = canonical(run())
    target = Path(path)
    if target.exists():
        raise FileExistsError("never overwrite a preexisting receipt")
    target.write_bytes(lzma.compress(data, preset=6, format=lzma.FORMAT_XZ))
    print(json.dumps({"uncompressed_sha256": hashlib.sha256(data).hexdigest(),
                      "compressed_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                      "rows": len(run()["rows"])}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    write(args.output)
