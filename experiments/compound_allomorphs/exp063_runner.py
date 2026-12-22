"""EXP063 runner: admitted gold rows in, frozen-protocol receipt out.

Input is normalized JSONL, one lemgram per line:
  {"surface": str,
   "segments": [{"form": str, "lexeme": str,
                 "kind": "root"|"binding"|"prefix"|"suffix"}, ...]}
The schema-mapping amendment owns converting admitted CoDeRooMor bytes to
this shape; this runner owns everything after that and is tested on mock
rows only. It refuses to score when feasibility floors fail unless
--allow-underpowered is passed (protocol: report underpowered, do not
silently proceed as if powered).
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

from harness import ARMS, bootstrap_ci, mcnemar_power_n, paired_diff, score_arm, make_tokenizer  # noqa: E402

SPLIT_SALT = "EXP063-surface-v1|"
PRIMARY_ARMS = ["A0", "A1", "A2", "A3", "A4", "A5", "A6"]


def split_of(surface: str) -> str:
    digest = hashlib.sha256((SPLIT_SALT + surface).encode()).digest()
    bucket = int.from_bytes(digest[:8], "big") % 100
    return "train" if bucket < 65 else "validation" if bucket < 80 else "test"


def normalize(row: dict) -> dict:
    surface = row["surface"]
    segments = row["segments"]
    if "".join(s["form"] for s in segments) != surface:
        raise ValueError(f"segments do not reconstruct surface: {surface!r}")
    roots = [s for s in segments if s["kind"] == "root"]
    affixes = [s for s in segments if s["kind"] in ("prefix", "suffix")]
    bindings = [s["form"] for s in segments if s["kind"] == "binding"]
    if len(roots) >= 2:
        cohort = "compound"
    elif affixes:
        cohort = "derivation"
    else:
        cohort = "simplex"
    boundaries, pos = [], 0
    for segment in segments:
        if segment["kind"] == "root" and pos:
            boundaries.append(pos)
        pos += len(segment["form"])
    stratum = ("binding_" + "+".join(bindings)) if bindings else "direct"
    return {"surface": surface, "boundaries": tuple(boundaries),
            "lexemes": tuple(s["lexeme"] for s in roots),
            "cohort": cohort, "stratum": stratum,
            "split": split_of(surface)}


def build_lexicon(train_rows):
    """D2: training surfaces + annotated roots, weight 1 + train count."""
    counts = Counter()
    for row in train_rows:
        counts[row["surface"]] += 1
        for lexeme in row["lexemes"]:
            counts[lexeme] += 1
    return {form: 1 + count for form, count in counts.items()}


def assert_no_leakage(rows, lexicon):
    train_surfaces = {r["surface"] for r in rows if r["split"] == "train"}
    for row in rows:
        if row["split"] == "test" and row["surface"] in lexicon \
                and row["surface"] not in train_surfaces:
            raise AssertionError(f"test surface in lexicon: {row['surface']}")
    splits = {}
    for row in rows:
        previous = splits.setdefault(row["surface"], row["split"])
        if previous != row["split"]:
            raise AssertionError(f"surface in two splits: {row['surface']}")


def feasibility(test_rows):
    cohorts = Counter(r["cohort"] for r in test_rows)
    strata = Counter(r["stratum"] for r in test_rows
                     if r["cohort"] == "compound")
    return {
        "test_cohorts": dict(cohorts),
        "compound_strata": dict(strata),
        "floors_met": cohorts["compound"] >= 200
        and cohorts["simplex"] >= 200,
        "strata_below_30": sorted(s for s, n in strata.items() if n < 30),
        # EXP064 discordant-rate shape; minimum detectable delta at 80%.
        "mcnemar_n_at_discordant_0.06": {
            f"{int(d*100)}pp": mcnemar_power_n(0.06, d)
            for d in (0.01, 0.02, 0.03)},
    }


def run(rows, allow_underpowered=False):
    normalized = [normalize(r) for r in rows]
    train = [r for r in normalized if r["split"] == "train"]
    test = [r for r in normalized if r["split"] == "test"]
    lexicon = build_lexicon(train)
    assert_no_leakage(normalized, lexicon)
    report = feasibility(test)
    if not report["floors_met"] and not allow_underpowered:
        return {"status": "underpowered_not_scored", "feasibility": report}
    arms, per_arm_rows = {}, {}
    for arm in PRIMARY_ARMS:
        per_arm_rows[arm], arms[arm] = score_arm(
            make_tokenizer(lexicon, arm), test)
    # A2 diagnostic from the amendment proposal; labelled, cannot promote.
    _, diagnostic = score_arm(
        make_tokenizer(lexicon, "A5", {"unknown_score": -100.0}), test)
    comparisons = {}
    for arm in PRIMARY_ARMS[1:]:
        diff = paired_diff(per_arm_rows["A0"], per_arm_rows[arm])
        comparisons[arm] = {
            **diff,
            "bootstrap_ci": bootstrap_ci(per_arm_rows["A0"],
                                         per_arm_rows[arm]),
        }
    return {"status": "scored", "feasibility": report, "arms": arms,
            "diagnostic_A5_nothreshold": diagnostic,
            "paired_vs_A0": comparisons,
            "lexicon_size": len(lexicon)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True,
                        help="normalized JSONL (post schema-mapping)")
    parser.add_argument("--out", required=True, help="receipt JSON path")
    parser.add_argument("--allow-underpowered", action="store_true")
    args = parser.parse_args(argv)
    with open(args.input, encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    receipt = run(rows, allow_underpowered=args.allow_underpowered)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=1, ensure_ascii=False)
    print(receipt["status"], receipt["feasibility"]["test_cohorts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
