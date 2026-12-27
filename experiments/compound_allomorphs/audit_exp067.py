"""EXP067 receipt consistency checker.

Recomputes every aggregate from the receipt's per-row predictions
using exp067_runner.aggregate67 / paired_ci67 and rejects any
receipt whose stored metrics disagree. Usage:

    python3 audit_exp067.py --receipt exp067_test.json

Exit code 0 only when every check passes.
"""
from __future__ import annotations

import argparse
from collections import Counter
import re
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from exp067_runner import (DEFAULT_SPAN, GRID_PENALTIES, GRID_PER_CHAR,
                           aggregate67, paired_ci67)  # noqa: E402


class AuditError(ValueError):
    pass


def audit(receipt: dict) -> None:
    if not isinstance(receipt, dict) or receipt.get("format") != "EXP067-test-v1":
        raise AuditError("unexpected test receipt format")
    try:
        _audit(receipt)
    except (KeyError, TypeError, AttributeError) as exc:
        raise AuditError("malformed receipt") from exc


def _audit(receipt):
    if receipt.get("status") != "scored":
        raise AuditError("receipt is not a scored test receipt")
    if receipt.get("promotion_eligible") is not False:
        raise AuditError("EXP067 receipts are never promotion-eligible")
    selection = receipt.get("selection")
    if not isinstance(selection, dict) or set(selection) != {"B1", "B2"}:
        raise AuditError("incomplete validation selection")
    required = {"B0", "B1", "B2"}
    for arm, span in selection.items():
        if (not isinstance(span, dict) or span.keys() != DEFAULT_SPAN.keys()
                or any(type(v) not in (int, float) for v in span.values())
                or span["unknown_span_penalty"] not in GRID_PENALTIES
                or span["unknown_span_per_char"] not in GRID_PER_CHAR):
            raise AuditError("invalid span selection")
        if span != DEFAULT_SPAN:
            required.add(arm + "-default")
    predictions, arms = receipt["predictions"], receipt["arms"]
    if (set(arms) != required or set(predictions) != required
            or set(receipt["paired_vs_B0"]) != {"B1", "B2"}):
        raise AuditError("missing or unexpected arm")
    reference = None
    for arm, metrics in sorted(arms.items()):
        rows = predictions[arm]
        if not isinstance(rows, list) or not rows:
            raise AuditError("missing predictions")
        identities = []
        for row in rows:
            if (not re.fullmatch("[0-9a-f]{64}", row["surface_hash"])
                    or row["cohort"] not in ("compound", "simplex", "derivation")
                    or not isinstance(row["stratum"], str)
                    or any(type(row[k]) is not bool for k in (
                        "unknown_constituent", "exact", "oracle", "partial", "split",
                        "unknown", "abstained", "round_trip"))
                    or row["exact"] and not row["oracle"]):
                raise AuditError("invalid prediction")
            identities.append((row["surface_hash"], row["cohort"], row["stratum"],
                               row["unknown_constituent"]))
        if (len({item[0] for item in identities}) != len(rows)
                or dict(Counter(item[1] for item in identities)) != receipt["test_cohorts"]
                or reference is not None and identities != reference):
            raise AuditError("inconsistent prediction inventory")
        reference = identities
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
