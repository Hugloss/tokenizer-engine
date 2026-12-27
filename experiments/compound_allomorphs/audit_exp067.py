"""Independent EXP067 receipt auditor.

Recomputes every aggregate from the receipt's per-row predictions
using exp067_runner.aggregate67 / paired_ci67 and rejects any
receipt whose stored metrics disagree. Usage:

    python3 audit_exp067.py --receipt exp067_test.json

Exit code 0 only when every check passes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp067_runner import aggregate67, paired_ci67  # noqa: E402


class AuditError(ValueError):
    pass


def audit(receipt: dict) -> None:
    if receipt.get("status") != "scored":
        raise AuditError("receipt is not a scored test receipt")
    if receipt.get("promotion_eligible") is not False:
        raise AuditError("EXP067 receipts are never promotion-eligible")
    if not receipt.get("selection"):
        raise AuditError("test receipt has no recorded validation selection")
    predictions, arms = receipt["predictions"], receipt["arms"]
    for arm, metrics in arms.items():
        if aggregate67(predictions[arm]) != metrics:
            raise AuditError(f"arm {arm} metrics do not recompute")
    for arm, comparison in receipt["paired_vs_B0"].items():
        expected = {
            "target": paired_ci67(predictions["B0"], predictions[arm],
                                  unknown_only=True),
            "all_compounds": paired_ci67(predictions["B0"],
                                         predictions[arm]),
        }
        if comparison != expected:
            raise AuditError(f"paired comparison for {arm} does not recompute")
    if any(metrics["round_trip_rate"] != 1.0 for metrics in arms.values()):
        raise AuditError("round-trip rate below 100%")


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
