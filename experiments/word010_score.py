"""Score semantic evidence on authored development cases, not class labels."""
import json
from pathlib import Path


def score(cases, predictions):
    """Require one prediction per case; missing fields count as errors."""
    ids = [case["id"] for case in cases]
    if len(set(ids)) != len(ids) or set(ids) != set(predictions):
        raise ValueError("case IDs must be unique and match predictions")
    fields = ("predicates", "head", "insufficient_family_evidence")
    totals = {field: {"correct": 0, "total": 0} for field in fields}
    failures = []
    for case in cases:
        prediction = predictions[case["id"]]
        for field in fields:
            if field not in case:
                continue
            totals[field]["total"] += 1
            # JSON numbers 0 and 1 compare equal to False and True in Python.
            if (field in prediction
                    and (field != "insufficient_family_evidence"
                         or type(prediction[field]) is bool)
                    and prediction[field] == case[field]):
                totals[field]["correct"] += 1
            else:
                failures.append({"id": case["id"], "field": field})
    return {"metrics": totals, "failures": failures}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    dataset = json.loads(Path(__file__).with_name("word010_contrasts.json").read_text(encoding="utf-8"))
    predictions = json.loads(args.predictions.read_text(encoding="utf-8"))
    print(json.dumps(score(dataset["cases"], predictions), indent=2))


if __name__ == "__main__":
    main()
