"""Independent EXP063 receipt auditor (issue #157 follow-up).

Deliberately imports **nothing** from ``harness``, ``exp063_runner``
or ``tokenizer_engine``: the metric formulas below are re-derived
from the per-row prediction records in the receipt itself, so a
bug or drift in the shared scoring helpers cannot validate itself.
This addresses the weakness recorded in RESULTS_063.md ("The
auditor shares scoring helpers with the runner") for the checks
that are verifiable from a receipt alone.

What is verified from ``receipt["predictions"]``:

- every primary arm (A0..A6) and the labelled diagnostic arm
  aggregate recomputes exactly (all fields except ``seconds``,
  which is a measured wall time and is only required to be a
  finite nonnegative number);
- every ``paired_vs_A0`` gain/loss/tie and bootstrap CI
  (10,000 resamples, seed 63) recomputes exactly;
- the A5 error census partitions the A5 compound failures;
- every arm's ``round_trip_rate`` is 1.0;
- the derivation guard (Amendment A3) recomputes from the
  recomputed aggregates.

What cannot be verified from a receipt alone: ``root_disjoint``
arm metrics (their per-row predictions are not stored; only
structural consistency -- compound-only counts, support, round
trips -- is checked) and the feasibility / inventory blocks.
A passing audit of a *mock* receipt proves only that the receipt
is internally consistent; it says nothing about gold data, which
remains private. Usage:

    python3 independent_audit.py --receipt receipt.json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re

PRIMARY_ARMS = ["A0", "A1", "A2", "A3", "A4", "A5", "A6"]
DIAGNOSTIC_ARM = "diagnostic_A5_nothreshold"
DIAGNOSTIC_CONFIG = {
    "base": "A5", "unknown_score": -100.0,
    "amendment": "AMENDMENT_063_2026-12-22 A2",
    "cannot_promote": True}
ERROR_CENSUS_KEYS = frozenset(("unknown_constituent", "ranking", "coverage"))


class IndependentAuditError(ValueError):
    pass


def _rate(rows, key):
    return sum(r[key] for r in rows) / len(rows) if rows else None


def aggregate(per_row):
    """Recompute arm metrics from per-row outcomes (no ``seconds``)."""
    def cohort(name):
        return [r for r in per_row if r["cohort"] == name]

    compounds, simplex, derivations = (cohort("compound"), cohort("simplex"),
                                       cohort("derivation"))
    tp = sum(r["tp"] for r in compounds)
    fp = sum(r["fp"] for r in compounds)
    fn = sum(r["fn"] for r in compounds)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    strata = {}
    for r in compounds:
        strata.setdefault(r["stratum"], []).append(r)
    mechanisms = {}
    for r in compounds:
        for name in r.get("mechanisms", ()):
            mechanisms.setdefault(name, []).append(r)
    return {
        "n_compound": len(compounds), "n_simplex": len(simplex),
        "n_derivation": len(derivations),
        "exact_boundary": _rate(compounds, "exact"),
        "oracle_top8": _rate(compounds, "oracle"),
        "lexeme_exact": _rate(compounds, "lexeme_exact"),
        "boundary_precision": precision, "boundary_recall": recall,
        "boundary_f1": (2 * precision * recall / (precision + recall)
                        if precision + recall else 0.0),
        "unknown_rate": _rate(compounds, "unknown"),
        "simplex_false_split": _rate(simplex, "split"),
        "derivation_split": _rate(derivations, "split"),
        "abstention_rate": _rate(per_row, "abstained"),
        "decide_exact_compound": _rate(compounds, "decide_exact"),
        "round_trip_rate": _rate(per_row, "round_trip"),
        "strata": {name: {"n": len(rs), "exact": _rate(rs, "exact"),
                          "oracle": _rate(rs, "oracle")}
                   for name, rs in sorted(strata.items())},
        "mechanisms": {name: {"n": len(rs), "exact": _rate(rs, "exact"),
                              "oracle": _rate(rs, "oracle")}
                       for name, rs in sorted(mechanisms.items())},
    }


def _pairs(per_row_a, per_row_b):
    if len(per_row_a) != len(per_row_b):
        raise IndependentAuditError("paired arms have different row counts")
    for a, b in zip(per_row_a, per_row_b):
        if (a["cohort"] != b["cohort"]
                or a.get("surface_hash") != b.get("surface_hash")):
            raise IndependentAuditError("misaligned paired outcomes")
        yield a, b


def paired_diff(per_row_a, per_row_b, cohort="compound"):
    gain = loss = tie = 0
    for a, b in _pairs(per_row_a, per_row_b):
        if a["cohort"] != cohort:
            continue
        if b["exact"] and not a["exact"]:
            gain += 1
        elif a["exact"] and not b["exact"]:
            loss += 1
        else:
            tie += 1
    return {"gain": gain, "loss": loss, "tie": tie}


def bootstrap_ci(per_row_a, per_row_b, cohort="compound", resamples=10000,
                 seed=63):
    diffs = [int(b["exact"]) - int(a["exact"])
             for a, b in _pairs(per_row_a, per_row_b) if a["cohort"] == cohort]
    if not diffs:
        return None
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(rng.choice(diffs) for _ in range(n)) / n
                   for _ in range(resamples))
    return {"mean": sum(diffs) / n, "lo": means[int(0.025 * resamples)],
            "hi": means[int(0.975 * resamples) - 1], "n": n}


def derivation_guard(arms):
    base = arms["A0"]["derivation_split"]
    n = arms["A0"]["n_derivation"]
    per_arm, alerts = {}, []
    for arm in PRIMARY_ARMS:
        rate = arms[arm]["derivation_split"]
        delta = (None if rate is None or base is None
                 else round(rate * n) - round(base * n))
        per_arm[arm] = {"derivation_split": rate,
                        "increase_over_A0_pp": 100 * delta / n
                        if delta is not None else None}
        if delta is not None and 100 * delta > 5 * n:
            alerts.append(arm)
    return {"threshold_pp": 5.0, "n_derivation": n,
            "per_arm": per_arm, "alerts": alerts}


def _check_stored_metrics(stored, recomputed, arm: str) -> None:
    if not isinstance(stored, dict):
        raise IndependentAuditError(f"{arm} metrics are not an object")
    seconds = stored.get("seconds")
    if (type(seconds) not in (int, float) or not math.isfinite(seconds)
            or seconds < 0):
        raise IndependentAuditError(f"{arm} seconds is not a finite "
                                    "nonnegative number")
    if set(stored) != set(recomputed) | {"seconds"}:
        raise IndependentAuditError(f"{arm} metric keys do not match")
    for key, expected in recomputed.items():
        if stored[key] != expected:
            raise IndependentAuditError(
                f"{arm} metric {key} does not recompute")


def _index(rows):
    if not isinstance(rows, list) or not rows:
        raise IndependentAuditError("missing predictions")
    seen = set()
    index = []
    for row in rows:
        identity = row["surface_hash"]
        if (not re.fullmatch("[0-9a-f]{64}", identity) or identity in seen
                or row["cohort"] not in ("compound", "simplex", "derivation")
                or not isinstance(row["stratum"], str)
                or any(type(row[k]) is not bool for k in (
                    "exact", "oracle", "round_trip", "split", "lexeme_exact",
                    "abstained", "unknown", "decide_exact"))
                or any(type(row[k]) is not int or row[k] < 0 for k in ("tp", "fp", "fn"))
                or not row["round_trip"]):
            raise IndependentAuditError("invalid or duplicate prediction")
        seen.add(identity)
        gold = tuple(row["gold_boundaries"])
        if (any(type(i) is not int or i <= 0 for i in gold)
                or tuple(sorted(set(gold))) != gold):
            raise IndependentAuditError("invalid gold cuts")
        ranked = row["ranked"]
        if not isinstance(ranked, list) or not 1 <= len(ranked) <= 8:
            raise IndependentAuditError("invalid top eight")
        hits = []
        for analysis in ranked:
            cuts = tuple(analysis["boundaries"])
            if (any(type(i) is not int or i <= 0 for i in cuts)
                    or tuple(sorted(set(cuts))) != cuts
                    or analysis["status"] not in ("recognized", "unknown", "partial")):
                raise IndependentAuditError("invalid ranked analysis")
            hits.append(analysis["status"] == "recognized" and cuts == gold)
        a, b = set(gold), set(ranked[0]["boundaries"])
        recognized = ranked[0]["status"] == "recognized"
        if (row["exact"] != hits[0] or row["oracle"] != any(hits)
                or row["unknown"] == recognized or row["split"] != (recognized and bool(b))
                or (row["tp"], row["fp"], row["fn"]) != (len(a & b), len(b - a), len(a - b))):
            raise IndependentAuditError("ranked evidence mismatch")
        index.append((identity, row["cohort"], row["stratum"], gold, tuple(row["mechanisms"])))
    return index


def _threshold_counts(rows, diagnostic):
    result = dict(recovered_top1=0, already_in_top8=0, recovered_top8_only=0,
                  outside_both_top8=0)
    for row, alt in _pairs(rows, diagnostic):
        if row["cohort"] == "compound" and not row["exact"]:
            key = ("recovered_top1" if alt["exact"] else
                   "already_in_top8" if row["oracle"] else
                   "recovered_top8_only" if alt["oracle"] else "outside_both_top8")
            result[key] += 1
    return result


def audit(receipt: dict) -> None:
    try:
        _audit(receipt)
    except (KeyError, TypeError, IndexError, AttributeError, OverflowError) as exc:
        raise IndependentAuditError("malformed evidence") from exc


def _audit(receipt: dict) -> None:
    """Raise IndependentAuditError unless the receipt is consistent."""
    if receipt.get("format") != "EXP063-mock-v4" or receipt.get("status") != "scored":
        raise IndependentAuditError("receipt is not a scored test receipt")
    if receipt.get("promotion_eligible") is not False:
        raise IndependentAuditError("EXP063 receipts are never promotion-eligible")
    predictions, arms = receipt["predictions"], receipt["arms"]
    if (set(arms) != set(PRIMARY_ARMS)
            or set(predictions) != {*PRIMARY_ARMS, DIAGNOSTIC_ARM}
            or set(receipt.get("paired_vs_A0", {})) != set(PRIMARY_ARMS[1:])):
        raise IndependentAuditError("incomplete or unexpected arms or comparisons")
    if receipt["diagnostic_config"] != DIAGNOSTIC_CONFIG:
        raise IndependentAuditError("diagnostic arm is not the labelled A2 arm")
    reference = _index(predictions["A0"])
    for arm in (*PRIMARY_ARMS[1:], DIAGNOSTIC_ARM):
        if _index(predictions[arm]) != reference:
            raise IndependentAuditError("misaligned cohort or diagnostic")
    if len(reference) != receipt["split_counts"]["test"]:
        raise IndependentAuditError("test count mismatch")
    if receipt["A5_threshold_census"] != _threshold_counts(
            predictions["A5"], predictions[DIAGNOSTIC_ARM]):
        raise IndependentAuditError("threshold census mismatch")
    recomputed_arms = {}
    for arm in PRIMARY_ARMS:
        recomputed = aggregate(predictions[arm])
        _check_stored_metrics(arms[arm], recomputed, arm)
        recomputed_arms[arm] = recomputed
    _check_stored_metrics(receipt[DIAGNOSTIC_ARM], aggregate(
        predictions[DIAGNOSTIC_ARM]), DIAGNOSTIC_ARM)
    for arm, comparison in receipt["paired_vs_A0"].items():
        expected = {**paired_diff(predictions["A0"], predictions[arm]),
                    "bootstrap_ci": bootstrap_ci(predictions["A0"],
                                                 predictions[arm])}
        if comparison != expected:
            raise IndependentAuditError(
                f"paired comparison for {arm} does not recompute")
    a5_compound_failures = sum(
        1 for r in predictions["A5"]
        if r["cohort"] == "compound" and not r["exact"])
    census = receipt["error_census_A5"]
    if (not isinstance(census, dict) or set(census) != ERROR_CENSUS_KEYS
            or any(type(n) is not int or n < 0 for n in census.values())
            or sum(census.values()) != a5_compound_failures):
        raise IndependentAuditError(
            "error census does not partition A5 compound failures")
    if any(metrics["round_trip_rate"] != 1.0
           for metrics in recomputed_arms.values()):
        raise IndependentAuditError("round-trip rate below 100%")
    if receipt["derivation_guard"] != derivation_guard(recomputed_arms):
        raise IndependentAuditError("derivation guard does not recompute")
    block = receipt.get("root_disjoint")
    _check_root_disjoint(block)
    # Mixed roots and test-only roots omit both train-only and validation-only groups.
    if (any(type(block[k]) is not int or block[k] < 0
            for k in ("test_support", "excluded_compounds"))
            or block["test_support"] + block["excluded_compounds"] > recomputed_arms["A0"]["n_compound"]):
        raise IndependentAuditError("invalid root-disjoint totals")


def _check_root_disjoint(block) -> None:
    """Structural checks for stored-only root-disjoint metrics.

    Per-row predictions for the root-disjoint diagnostic are not
    stored, so its arm metrics cannot be recomputed. What *is*
    checkable: the diagnostic admits compounds only, so both arms
    must report zero simplex/derivation rows and a compound count
    equal to ``test_support``, with 100% round trips.
    """
    if not isinstance(block, dict):
        raise IndependentAuditError("root_disjoint block is missing")
    arms = block.get("arms")
    if set(arms or {}) != {"A0", "A5"}:
        raise IndependentAuditError(
            "root_disjoint arms must be exactly A0 and A5")
    for arm, metrics in arms.items():
        if not isinstance(metrics, dict):
            raise IndependentAuditError(f"root_disjoint {arm} is not an object")
        if (metrics.get("n_simplex") != 0
                or metrics.get("n_derivation") != 0
                or metrics.get("n_compound") != block.get("test_support")):
            raise IndependentAuditError(
                f"root_disjoint {arm} counts are inconsistent with a "
                "compound-only diagnostic")
        if metrics.get("round_trip_rate") != 1.0:
            raise IndependentAuditError(
                f"root_disjoint {arm} round-trip rate below 100%")


def aggregate_only_summary(receipt: dict) -> dict:
    """Aggregate-only audit summary: metrics, never row-level data.

    Re-audits the receipt first, then returns only the recomputed
    arm metrics, paired comparisons, diagnostic metrics and
    derivation guard -- no predictions, surfaces or hashes. This
    is the publishable form when the underlying receipt is
    private: the summary can be shared without disclosing rows.
    """
    audit(receipt)
    predictions = receipt["predictions"]
    # Dynamic grouping labels and stored-only subtrees can contain private text.
    def summary(rows):
        return {k: v for k, v in aggregate(rows).items() if k not in ("strata", "mechanisms")}

    arms = {arm: summary(predictions[arm]) for arm in PRIMARY_ARMS}
    for arm in PRIMARY_ARMS:
        arms[arm]["seconds"] = receipt["arms"][arm]["seconds"]
    return {
        "status": "scored",
        "promotion_eligible": False,
        "arms": arms,
        "diagnostic_A5_nothreshold": {
            **summary(predictions[DIAGNOSTIC_ARM]),
            "seconds": receipt[DIAGNOSTIC_ARM]["seconds"]},
        "paired_vs_A0": {
            arm: {**paired_diff(predictions["A0"], predictions[arm]),
                  "bootstrap_ci": bootstrap_ci(predictions["A0"],
                                               predictions[arm])}
            for arm in PRIMARY_ARMS[1:]},
        "derivation_guard": derivation_guard(arms),
        "error_census_A5": dict(receipt["error_census_A5"]),
        "root_disjoint": {k: receipt["root_disjoint"][k]
                          for k in ("test_support", "excluded_compounds")},
        "note": ("Aggregate-only summary from independent_audit; "
                 "root_disjoint metrics are stored-only and were not "
                 "recomputed from per-row predictions."),
    }


def _unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise IndependentAuditError("duplicate receipt key")
    return obj


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--summary", action="store_true",
                        help="print the aggregate-only summary as JSON "
                             "instead of just confirming the audit")
    args = parser.parse_args(argv)
    with open(args.receipt, encoding="utf-8") as handle:
        receipt = json.load(handle, object_pairs_hook=_unique)
    if args.summary:
        print(json.dumps(aggregate_only_summary(receipt),
                         ensure_ascii=False, indent=2, sort_keys=True))
    else:
        audit(receipt)
        print("independent audit OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
