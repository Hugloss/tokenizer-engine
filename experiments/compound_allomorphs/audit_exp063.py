"""EXP063 receipt consistency checks.

Recomputes primary and diagnostic arm metrics from the receipt's per-row predictions
using harness.aggregate / paired_diff / bootstrap_ci and rejects any
receipt whose stored metrics disagree. Also checks the diagnostic-arm labelling, the error-census partition,
and that round trips were 100%. Usage:

    python3 audit_exp063.py --receipt receipt.json

Exit code 0 only when every check passes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp063_runner import PRIMARY_ARMS, derivation_guard
from harness import aggregate, bootstrap_ci, paired_diff


class AuditError(ValueError):
    pass


def audit(receipt: dict) -> None:
    if receipt.get("status") != "scored":
        raise AuditError("receipt is not a scored test receipt")
    if receipt.get("promotion_eligible") is not False:
        raise AuditError("EXP063 receipts are never promotion-eligible")
    # Feasibility floors are reported, not re-gated here: mock receipts
    # are scored under an explicit underpowered override. The gold run
    # must additionally have floors_met=True (checked before scoring).
    predictions, arms = receipt["predictions"], receipt["arms"]
    if (set(arms) != set(PRIMARY_ARMS) or
            set(predictions) != {*PRIMARY_ARMS, "diagnostic_A5_nothreshold"} or
            set(receipt.get("paired_vs_A0", {})) != set(PRIMARY_ARMS[1:])):
        raise AuditError("incomplete or unexpected arms or comparisons")
    for arm, metrics in arms.items():
        if aggregate(predictions[arm], metrics["seconds"]) != metrics:
            raise AuditError(f"arm {arm} metrics do not recompute")
    diag = receipt["diagnostic_A5_nothreshold"]
    if aggregate(predictions["diagnostic_A5_nothreshold"],
                 diag["seconds"]) != diag:
        raise AuditError("diagnostic metrics do not recompute")
    if receipt["diagnostic_config"] != {
            "base": "A5", "unknown_score": -100.0,
            "amendment": "AMENDMENT_063_2026-12-22 A2",
            "cannot_promote": True}:
        raise AuditError("diagnostic arm is not the labelled A2 arm")
    for arm, comparison in receipt["paired_vs_A0"].items():
        expected = {**paired_diff(predictions["A0"], predictions[arm]),
                    "bootstrap_ci": bootstrap_ci(predictions["A0"],
                                                 predictions[arm])}
        if comparison != expected:
            raise AuditError(f"paired comparison for {arm} does not recompute")
    a5_compound_failures = sum(
        1 for r in predictions["A5"]
        if r["cohort"] == "compound" and not r["exact"])
    if sum(receipt["error_census_A5"].values()) != a5_compound_failures:
        raise AuditError("error census does not partition A5 failures")
    if any(metrics["round_trip_rate"] != 1.0 for metrics in arms.values()):
        raise AuditError("round-trip rate below 100%")
    guard = receipt["derivation_guard"]
    if guard != derivation_guard(arms):
        raise AuditError("derivation guard does not recompute")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", required=True)
    args = parser.parse_args(argv)
    with open(args.receipt, encoding="utf-8") as handle:
        audit(json.load(handle))
    print("audit OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
