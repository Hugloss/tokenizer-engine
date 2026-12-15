"""Freeze source-bound SEM002 arithmetic baselines as a diagnostic receipt.

This executes NO predictor or model inference; labels are used only by the
scorer/oracle arithmetic check. Never claim these as learned accuracy.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

from benchmarks.semantic_choices import benchmark as sem001
from benchmarks.semantic_counterbalance import benchmark as probe


def original_record(source_commit: str) -> dict:
    if (type(source_commit) is not str or len(source_commit) != 40
            or any(c not in "0123456789abcdef" for c in source_commit)):
        raise ValueError("the exact original source commit is required")
    if os.environ.get("PYTHONHASHSEED") not in ("0", "123"):
        raise ValueError("only preregistered hash seeds 0 and 123 are allowed")
    cases = probe.load_public_cases()
    baselines = probe.baseline_controls(cases)
    ids = [row["id"] for row in cases]
    if len(cases) != 36 or len(set(ids)) != 36:
        raise AssertionError("frozen 36-case public cohort changed")
    source_root = Path(__file__).resolve().parents[2]
    paths = {
        "original_cases": "benchmarks/semantic_choices/cases.jsonl",
        "original_sem001_scorer": "benchmarks/semantic_choices/benchmark.py",
        "paired_sem002_scorer": "benchmarks/semantic_counterbalance/benchmark.py",
        "paired_sem002_tests": "tests/test_semantic_counterbalance.py",
        "receipt_runner": "benchmarks/semantic_counterbalance/record.py",
    }
    source_sha = {
        key: sha256((source_root / path).read_bytes()).hexdigest()
        for key, path in paths.items()
    }
    if source_sha["original_cases"] != probe.PUBLIC_CASES_SHA256:
        raise AssertionError("SEM001 original case SHA256 drift")
    controls = {
        label: {
            "both_correct": report["paired"]["both_correct"],
            "semantic_consistent": report["paired"]["same_semantic_meaning"],
            "same_raw_position_selected": report["paired"][
                "same_raw_option_position_selected"
            ],
            "answerable_both_coverage": report["paired"][
                "answerable_both_coverage"
            ],
            "underspecified_both_abstained": report["paired"][
                "underspecified_both_abstained"
            ],
            "original_accuracy": report["original_accuracy"],
            "swapped_semantic_accuracy": report["swapped_semantic_accuracy"],
            "per_phenomenon": {
                name: {
                    "n": info["n"],
                    "both_correct": info["both_correct"],
                    "semantic_consistent": info["same_semantic_meaning"],
                } for name, info in report["per_phenomenon"].items()
            },
        } for label, report in baselines.items()
    }
    return {
        "study": "SEM002",
        "source_commit": source_commit,
        "preregistered": "d939a644d5eee12fe4c793fcadf504f449010f06",
        "cohort": "original_public_sem001_nonblind",
        "source": source_sha,
        "original_inputs_sha256": baselines["always_a_both"][
            "original_inputs_sha256"
        ],
        "swapped_inputs_sha256": baselines["always_a_both"][
            "swapped_inputs_sha256"
        ],
        "seed": os.environ["PYTHONHASHSEED"],
        "python": platform.python_version(),
        "cases": len(cases),
        "phenomena": sorted(sem001.PHENOMENA),
        "gold_balance": {"a": 15, "b": 15, "abstain": 6},
        "controls": controls,
        "external_model_predictions_tested": False,
        "private_source_rows_loaded": False,
        "learned_model_accuracy_claim": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("refuse to overwrite original source receipt or create folders")
    result = original_record(args.source_commit)
    output = json.dumps(result, indent=2, sort_keys=True) + "\n"
    args.output.write_text(output, encoding="utf-8")
    print("SEM002_ORIGINAL_SHA256", sha256(output.encode("utf-8")).hexdigest())
    print("SEM002_ORIGINAL_JSON_START")
    print(output, end="")
    print("SEM002_ORIGINAL_JSON_END")


if __name__ == "__main__":
    main()
