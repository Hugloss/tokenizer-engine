"""WSD017: source-free replay of WSD015 DEV positive-only similarity gate.

Only the original, independently audited 500 DEV numerical records are
opened. No SweWiC TEST entry, publisher original source, raw context,
semantic label, external network call or model training occurs.
"""

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform

from tokenizer_engine.positive_only_gate import (
    choose_positive_only_cutoff, positive_only_decision,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = HERE / "WSD017_dev_source.json"
STUDY = "WSD017_positive_only_equivalence_from_WSD015_DEV"
SCOPE = "source_free_post_existing_dev_audit_not_blind"
ORIGINAL_DEV_SHA256 = "8c3cdee0d917c227094c9ca7910b03320c0870cbd55c4983dca8c015e6da8eb9"
SALT = "WSD017-calibration-v1|"
GRID = (.05, .06, .07, .08, .09, .10, .12, .15, .20, .25)
CALIBRATION_COUNT = 300
AUDIT_COUNT = 200
MIN_CLASS_SUPPORT = 75
MIN_SELECTED = 12
MIN_POSITIVE_SUPPORT = 5
MAX_FALSE_DISCOVERY = .15
SUCCESS_AUDIT_MIN_SELECTED = 10
SUCCESS_AUDIT_MIN_PRECISION_GAIN = .10
BASELINE_CUTOFF = .05
SOURCE_PATHS = (
    "src/tokenizer_engine/positive_only_gate.py",
    "experiments/positive_equivalence_gate/evaluate.py",
    "experiments/positive_equivalence_gate/PROTOCOL_WSD017.md",
)


def _canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(value) -> str:
    return sha256(_canonical(value)).hexdigest()


def read_original_dev() -> tuple[dict, ...]:
    original = json.loads(SOURCE.read_text(encoding="utf-8"))
    if (type(original) is not dict or set(original) !=
            {"study", "original_WSD015_dev_trace_sha256", "dev"} or
            original["study"] != "WSD017_source_WSD015_DEV_only" or
            original["original_WSD015_dev_trace_sha256"] != ORIGINAL_DEV_SHA256):
        raise ValueError("unapproved WSD015 DEV provenance")
    rows = original["dev"]
    if type(rows) is not list or len(rows) != 500:
        raise ValueError("WSD015 DEV row count changed")
    if _digest(rows) != ORIGINAL_DEV_SHA256:
        raise ValueError("immutable original WSD015 DEV source digest differs")
    if sum(row.get("gold_same") is True for row in rows) != 250:
        raise ValueError("original WSD015 DEV gold balance changed")
    for number, row in enumerate(rows, 1):
        if (type(row) is not dict or
                set(row) != {"case_id", "gold_same", "decisions", "dev_score"} or
                row["case_id"] != f"dev:{number}" or
                type(row["gold_same"]) is not bool or
                type(row["dev_score"]) is not float or
                not 0 <= row["dev_score"] <= 1 or
                type(row["decisions"]) is not dict or
                set(row["decisions"]) != {"baseline", "guarded"} or
                type(row["decisions"]["baseline"]) is not bool or
                type(row["decisions"]["guarded"]) is not bool):
            raise ValueError("invalid original DEV record or source identity")
        if (row["decisions"]["baseline"] is not
                (row["dev_score"] >= BASELINE_CUTOFF)):
            raise ValueError("WSD015 original baseline prediction drift")
    return tuple(rows)


def partition(rows: tuple[dict, ...]) -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    if len(rows) != 500 or len({x["case_id"] for x in rows}) != 500:
        raise ValueError("complete original DEV IDs required")
    sorted_rows = sorted(rows, key=lambda x: (
        sha256((SALT + x["case_id"]).encode("utf-8")).hexdigest(),
        x["case_id"],
    ))
    cal = tuple(sorted_rows[:CALIBRATION_COUNT])
    audit = tuple(sorted_rows[CALIBRATION_COUNT:])
    if len(audit) != AUDIT_COUNT:
        raise ValueError("wrong frozen DEV partition sizes")
    for group in (cal, audit):
        n_positive = sum(x["gold_same"] for x in group)
        n_negative = len(group) - n_positive
        if n_positive < MIN_CLASS_SUPPORT or n_negative < MIN_CLASS_SUPPORT:
            raise ValueError("frozen ID-only DEV split lacks both classes")
    return cal, audit


def counts(rows: tuple[dict, ...], cutoff: float | None) -> dict:
    positives = sum(row["gold_same"] for row in rows)
    negatives = len(rows) - positives
    selected = tuple(positive_only_decision(row["dev_score"], cutoff) for row in rows)
    tp = sum(p is True and row["gold_same"] for p, row in zip(selected, rows))
    fp = sum(p is True and not row["gold_same"] for p, row in zip(selected, rows))
    n = len(rows)
    return {
        "n": n,
        "positive_gold": positives,
        "negative_gold": negatives,
        "positive_selected": tp + fp,
        "abstained": n - tp - fp,
        "tp": tp,
        "fp": fp,
        "positive_recall": tp / positives if positives else None,
        "false_positive_rate": fp / negatives if negatives else None,
        "selected_precision": tp / (tp + fp) if tp + fp else None,
        "false_discovery_fraction": fp / (tp + fp) if tp + fp else None,
        "overall_positive_selection_rate": (tp + fp) / n,
    }


def _trace(rows, cutoff: float | None, arm: str):
    return tuple(
        {"case_id": x["case_id"], "gold_same": x["gold_same"],
         "dev_score": x["dev_score"],
         "positive_decision": positive_only_decision(x["dev_score"], cutoff),
         "arm": arm}
        for x in rows
    )


def evaluate() -> tuple[dict, dict]:
    source = read_original_dev()
    cal, audit_rows = partition(source)
    chosen = choose_positive_only_cutoff(
        ((row["dev_score"], row["gold_same"]) for row in cal),
        scope="calibration",
        source_sha256=_digest(cal),
        cutoffs=GRID,
        min_selected=MIN_SELECTED,
        max_false_discovery_fraction=MAX_FALSE_DISCOVERY,
        min_positive_support=MIN_POSITIVE_SUPPORT,
    )
    arms = {"always_abstain": None, "WSD014_baseline": BASELINE_CUTOFF,
            "positive_only_guard": chosen.cutoff}
    cal_metrics = {name: counts(cal, cutoff) for name, cutoff in arms.items()}
    audit_metrics = {name: counts(audit_rows, cutoff) for name, cutoff in arms.items()}
    baseline = audit_metrics["WSD014_baseline"]
    challenger = audit_metrics["positive_only_guard"]
    accepted = bool(
        chosen.selected is not None and
        challenger["positive_selected"] >= SUCCESS_AUDIT_MIN_SELECTED and
        baseline["selected_precision"] is not None and
        challenger["selected_precision"] is not None and
        challenger["selected_precision"] >=
        baseline["selected_precision"] + SUCCESS_AUDIT_MIN_PRECISION_GAIN
    )
    # Evaluation only; never retune or alter the calibration-selected cutoff.
    original_source_sha = sha256(SOURCE.read_bytes()).hexdigest()
    data = {
        "study": STUDY,
        "scope": SCOPE,
        "base_source": "WSD015 previously verified original SweWiC DEV numerical evidence",
        "original_WSD015_dev_sha256": ORIGINAL_DEV_SHA256,
        "source_dev_file_sha256": original_source_sha,
        "source_code_sha256": {
            path: sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS
        },
        "python": platform.python_version(),
        "n_original_dev": len(source),
        "n_calibration": len(cal),
        "n_dev_audit": len(audit_rows),
        "partition_salt": SALT,
        "calibration_case_ids_sha256": _digest([x["case_id"] for x in cal]),
        "audit_case_ids_sha256": _digest([x["case_id"] for x in audit_rows]),
        "policy": {
            "grid": list(GRID),
            "min_selected": MIN_SELECTED,
            "min_positive_support": MIN_POSITIVE_SUPPORT,
            "max_false_discovery_fraction": MAX_FALSE_DISCOVERY,
            "chosen_cutoff": chosen.cutoff,
            "reason": chosen.reason,
            "observations_sha256": chosen.observations_sha256,
            "candidate_curve": [asdict(item) for item in chosen.candidate_curve],
        },
        "calibration_metrics": cal_metrics,
        "audit_metrics": audit_metrics,
        "audit_success_criterion_met": accepted,
        "audit_success_min_selected": SUCCESS_AUDIT_MIN_SELECTED,
        "audit_success_min_precision_gain": SUCCESS_AUDIT_MIN_PRECISION_GAIN,
        "not_production_released": True,
        "limitations": [
            "WSD015 original DEV annotations were already exposed to previous research",
            "this calibration/audit split is ID-only but not an independent publisher/lemma holdout",
            "same vs abstain is NOT verified synonym equivalence or a safe rewrite",
            "no publisher TEST cases used or parsed; original sentences never acquired",
        ],
    }
    traces = {
        "study": STUDY,
        "calibration": {
            name: _trace(cal, cutoff, name)
            for name, cutoff in arms.items()
        },
        "audit": {
            name: _trace(audit_rows, cutoff, name)
            for name, cutoff in arms.items()
        },
    }
    data["full_trace_sha256"] = _digest(traces)
    return data, traces


if __name__ == "__main__":
    summary, traces = evaluate()
    print("WSD017_SUMMARY_JSON=" + _canonical(summary).decode("utf-8"))
    print("WSD017_TRACES_JSON=" + _canonical(traces).decode("utf-8"))
