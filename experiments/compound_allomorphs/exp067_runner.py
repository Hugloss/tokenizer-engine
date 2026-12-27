"""EXP067 unknown-span arm on EXP063 gold rows (PROTOCOL_067.md).

Validation calibration selects one penalty configuration; the test
run reads the selection file and cannot reselect. Exact counts a
top analysis with status 'recognized' or 'partial' whose
boundaries equal gold.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import (SPLIT_SALT, assert_no_leakage, build_lexicon,
                           prepare, root_disjoint_rows)  # noqa: F401
from harness import ARMS, FROZEN_PENALTIES, bootstrap_ci  # noqa: E402
from tokenizer_engine.compounds import CompoundTokenizer  # noqa: E402

BASE_ARMS = {"B0": "A0", "B1": "A0", "B2": "A5"}
DEFAULT_SPAN = {"unknown_span_penalty": 0.0, "unknown_span_per_char": 0.05}
GRID_PENALTIES = (0.0, 0.5, 1.0, 2.0)
GRID_PER_CHAR = (0.05, 0.1, 0.2)


def make_tokenizer67(lexicon, arm, span=None):
    params = dict(FROZEN_PENALTIES)
    flags = dict(ARMS[BASE_ARMS[arm]])
    if arm in ("B1", "B2"):
        flags["allow_unknown_span"] = True
        if span:
            flags.update(span)
    return CompoundTokenizer(lexicon, max_parts=8, **params, **flags)


def score_arm67(tokenizer, rows, lexicon):
    per_row = []
    for row in rows:
        ranked = tokenizer.analyze(row["surface"], top_k=8)
        top = ranked[0]
        if not all(a.verify_round_trip() for a in ranked):
            raise AssertionError("analysis failed UTF-8 round trip")
        gold = tuple(row["boundaries"])
        per_row.append({
            "cohort": row["cohort"], "stratum": row["stratum"],
            "unknown_constituent": any(
                lexeme not in lexicon for lexeme in row["lexemes"]),
            "exact": top.boundaries == gold
            and top.status in ("recognized", "partial"),
            "oracle": any(a.boundaries == gold
                          and a.status in ("recognized", "partial")
                          for a in ranked),
            "partial": top.status == "partial",
            "split": len(top.pieces) > 1 and top.status != "unknown",
            "unknown": top.status == "unknown",
            "abstained": tokenizer.decide(row["surface"]).abstained,
            "round_trip": top.verify_round_trip(),
            "surface_hash": hashlib.sha256(
                (SPLIT_SALT + row["surface"]).encode()).hexdigest(),
        })
    return per_row, aggregate67(per_row)


def _rate(rows, key):
    return sum(r[key] for r in rows) / len(rows) if rows else None


def aggregate67(per_row):
    def cohort(name):
        return [r for r in per_row if r["cohort"] == name]

    compounds = cohort("compound")
    target = [r for r in compounds if r["unknown_constituent"]]
    known = [r for r in compounds if not r["unknown_constituent"]]
    return {
        "n_compound": len(compounds), "n_target": len(target),
        "n_known": len(known), "n_simplex": len(cohort("simplex")),
        "n_derivation": len(cohort("derivation")),
        "exact_boundary": _rate(compounds, "exact"),
        "target_exact": _rate(target, "exact"),
        "known_exact": _rate(known, "exact"),
        "oracle_top8": _rate(compounds, "oracle"),
        "simplex_partial": _rate(cohort("simplex"), "partial"),
        "derivation_partial": _rate(cohort("derivation"), "partial"),
        "unknown_rate": _rate(compounds, "unknown"),
        "abstention_rate": _rate(per_row, "abstained"),
        "round_trip_rate": _rate(per_row, "round_trip"),
    }


def _paired67(base_rows, rows, unknown_only=False):
    diffs = []
    for a, b in zip(base_rows, rows, strict=True):
        if a["surface_hash"] != b["surface_hash"] or a["cohort"] != b["cohort"]:
            raise ValueError("misaligned paired outcomes")
        if a["cohort"] != "compound":
            continue
        if unknown_only and not a["unknown_constituent"]:
            continue
        diffs.append(int(b["exact"]) - int(a["exact"]))
    return diffs


def paired_ci67(base_rows, rows, unknown_only=False, resamples=10000,
                seed=67):
    import random
    diffs = _paired67(base_rows, rows, unknown_only)
    if not diffs:
        return None
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(rng.choice(diffs) for _ in range(n)) / n
                   for _ in range(resamples))
    return {"mean": sum(diffs) / n, "lo": means[int(0.025 * resamples)],
            "hi": means[int(0.975 * resamples) - 1], "n": n,
            "gain": sum(d == 1 for d in diffs),
            "loss": sum(d == -1 for d in diffs)}


def _increase(arm_metrics, base_metrics, key):
    if arm_metrics[key] is None or base_metrics[key] is None:
        return None
    return 100 * (arm_metrics[key] - base_metrics[key])


def select_configuration(grid):
    """Pre-registered selection: eligible on guards, then target exact.

    grid: {arm: {config_key: (span_dict, metrics)}}. Returns
    {arm: span_dict} for B1/B2, or package defaults when nothing is
    eligible.
    """
    selected = {}
    for arm, configs in grid.items():
        # Guard verdicts are computed against B0 in run_validation67.
        eligible = [(key, span, metrics)
                    for key, (span, metrics) in configs.items()
                    if metrics.get("eligible")]
        if not eligible:
            selected[arm] = dict(DEFAULT_SPAN)
            continue
        eligible.sort(key=lambda item: (-(item[2]["target_exact"] or -1.0),
                                        item[1]["unknown_span_penalty"],
                                        item[1]["unknown_span_per_char"]))
        selected[arm] = eligible[0][1]
    return selected


def run_validation67(rows):
    train, eligible, inventory = prepare(rows)
    validation = [r for r in eligible if r["split"] == "validation"]
    lexicon = build_lexicon(train)
    assert_no_leakage(train + eligible, lexicon)
    _, base = score_arm67(make_tokenizer67(lexicon, "B0"), validation,
                          lexicon)
    grid = {}
    for arm in ("B1", "B2"):
        grid[arm] = {}
        for penalty in GRID_PENALTIES:
            for per_char in GRID_PER_CHAR:
                span = {"unknown_span_penalty": penalty,
                        "unknown_span_per_char": per_char}
                _, metrics = score_arm67(
                    make_tokenizer67(lexicon, arm, span), validation,
                    lexicon)
                metrics = {**metrics,
                           "eligible": (
                               _increase(metrics, base, "simplex_partial")
                               is not None
                               and _increase(metrics, base, "simplex_partial")
                               <= 1.0
                               and _increase(metrics, base,
                                             "derivation_partial") <= 5.0)}
                grid[arm][f"{penalty},{per_char}"] = (span, metrics)
    selection = select_configuration(grid)
    return {
        "format": "EXP067-validation-v1", "promotion_eligible": False,
        "status": "validation_only", "inventory": inventory,
        "lexicon_size": len(lexicon),
        "validation_cohorts": dict(Counter(r["cohort"] for r in validation)),
        "B0": base,
        "grid": {arm: {key: metrics for key, (_, metrics) in configs.items()}
                 for arm, configs in grid.items()},
        "selection": selection,
    }


def run_test67(rows, selection):
    train, eligible, inventory = prepare(rows)
    test = [r for r in eligible if r["split"] == "test"]
    lexicon = build_lexicon(train)
    assert_no_leakage(train + eligible, lexicon)
    arms, per_arm_rows = {}, {}
    configs = {"B0": None}
    for arm in ("B1", "B2"):
        configs[arm] = selection[arm]
        if selection[arm] != DEFAULT_SPAN:
            configs[f"{arm}-default"] = dict(DEFAULT_SPAN)
    for arm, span in configs.items():
        base_arm = arm.split("-")[0]
        per_arm_rows[arm], arms[arm] = score_arm67(
            make_tokenizer67(lexicon, base_arm, span), test, lexicon)
    comparisons = {}
    for arm in ("B1", "B2"):
        comparisons[arm] = {
            "target": paired_ci67(per_arm_rows["B0"], per_arm_rows[arm],
                                  unknown_only=True),
            "all_compounds": paired_ci67(per_arm_rows["B0"],
                                         per_arm_rows[arm]),
        }
    return {
        "format": "EXP067-test-v1", "promotion_eligible": False,
        "status": "scored", "inventory": inventory,
        "lexicon_size": len(lexicon),
        "test_cohorts": dict(Counter(r["cohort"] for r in test)),
        "selection": selection, "arms": arms,
        "paired_vs_B0": comparisons, "predictions": per_arm_rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="gold JSONL")
    parser.add_argument("--out", required=True, help="receipt JSON path")
    parser.add_argument("--phase", choices=("validation", "test"),
                        required=True)
    parser.add_argument("--selection", help="selection JSON (test phase)")
    args = parser.parse_args(argv)
    with open(args.input, encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    if args.phase == "validation":
        receipt = run_validation67(rows)
        with open(args.out, "x", encoding="utf-8") as handle:
            json.dump(receipt, handle, indent=1, ensure_ascii=False)
        print("validation_only", receipt["validation_cohorts"],
              "selection:", receipt["selection"])
    else:
        if not args.selection:
            raise SystemExit("--selection is required for the test phase")
        with open(args.selection, encoding="utf-8") as handle:
            selection = json.load(handle)["selection"]
        receipt = run_test67(rows, selection)
        with open(args.out, "x", encoding="utf-8") as handle:
            json.dump(receipt, handle, indent=1, ensure_ascii=False)
        print("scored", receipt["test_cohorts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
