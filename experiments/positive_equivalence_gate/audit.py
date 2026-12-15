"""Independent, no-publisher audit of WSD017 positive-only calibration evidence.

Reconstruct source identity, frozen ID-only 300/200 DEV partition, original
ten-threshold curve, positive/abstain decisions and adverse DEV audit
outcomes. Never loads publisher source sentences or SweWiC TEST rows.
"""

from hashlib import sha256
import json
from pathlib import Path

from experiments.positive_equivalence_gate.evaluate import (
    AUDIT_COUNT, BASELINE_CUTOFF, CALIBRATION_COUNT, GRID, HERE,
    MAX_FALSE_DISCOVERY, MIN_CLASS_SUPPORT, MIN_POSITIVE_SUPPORT,
    MIN_SELECTED, ORIGINAL_DEV_SHA256, ROOT, SALT, SCOPE, SOURCE,
    SOURCE_PATHS, STUDY, SUCCESS_AUDIT_MIN_PRECISION_GAIN,
    SUCCESS_AUDIT_MIN_SELECTED,
)

SUMMARY = HERE / "receipt_WSD017.json"
TRACES = HERE / "receipt_WSD017_cases.json"
ORIGINAL_HEAD = "2ba47e30256db500a8df3311e615293c4c2da61a"
ORIGINAL_RUN = 49477082743
ORIGINAL_TRACE_SHA256 = "74d53aa96d71019d999c900cbe230c14816f4d74b97194f671304164919c1b25"
ARMS = ("WSD014_baseline", "always_abstain", "positive_only_guard")


def _require(condition, what):
    if not condition:
        raise ValueError("WSD017 source-free evidence rejected: " + what)


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def _split(source):
    """ID-only partition without inspecting gold/scores for ranking."""
    ordered = sorted(source, key=lambda x: (
        sha256((SALT + x["case_id"]).encode("utf-8")).hexdigest(),
        x["case_id"],
    ))
    return tuple(ordered[:CALIBRATION_COUNT]), tuple(ordered[CALIBRATION_COUNT:])


def _count(rows, cutoff):
    tp=fp=0
    for row in rows:
        if cutoff is not None and row["dev_score"] >= cutoff:
            if row["gold_same"]:
                tp+=1
            else:
                fp+=1
    n=len(rows)
    positives=sum(x["gold_same"] for x in rows)
    negatives=n-positives
    selected=tp+fp
    return {
        "n":n, "positive_gold":positives, "negative_gold":negatives,
        "positive_selected":selected, "abstained":n-selected,
        "tp":tp, "fp":fp,
        "positive_recall":tp/positives if positives else None,
        "false_positive_rate":fp/negatives if negatives else None,
        "selected_precision":tp/selected if selected else None,
        "false_discovery_fraction":fp/selected if selected else None,
        "overall_positive_selection_rate":selected/n,
    }


def audit(summary, traces):
    _require(type(summary) is dict and type(traces) is dict and
             summary.get("study") == STUDY and traces.get("study") == STUDY and
             summary.get("scope") == SCOPE,
             "wrong study or measured scope")
    _require(summary.get("original_WSD015_dev_sha256") == ORIGINAL_DEV_SHA256 and
             summary.get("source_dev_file_sha256") ==
             sha256(SOURCE.read_bytes()).hexdigest(),
             "source-only original archive identity changed")
    for path in SOURCE_PATHS:
        _require(summary.get("source_code_sha256",{}).get(path) ==
                 sha256((ROOT / path).read_bytes()).hexdigest(),
                 "model/protocol source modified after original measurement")
    source_pack = json.loads(SOURCE.read_text(encoding="utf-8"))
    _require(type(source_pack) is dict and set(source_pack) ==
             {"study", "original_WSD015_dev_trace_sha256", "dev"} and
             source_pack["study"] == "WSD017_source_WSD015_DEV_only" and
             source_pack["original_WSD015_dev_trace_sha256"] == ORIGINAL_DEV_SHA256,
             "unapproved WSD015 DEV derived source")
    rows = source_pack["dev"]
    _require(type(rows) is list and len(rows) == 500 and
             _digest(rows) == ORIGINAL_DEV_SHA256,
             "original 500-score DEV evidence differs")
    for i, row in enumerate(rows,1):
        _require(type(row) is dict and set(row) ==
                 {"case_id","dev_score","gold_same","decisions"} and
                 row["case_id"] == f"dev:{i}" and
                 type(row["gold_same"]) is bool and
                 type(row["dev_score"]) is float and
                 0 <= row["dev_score"] <= 1,
                 "malformed original DEV-only source record")
    _require(sum(row["gold_same"] for row in rows) == 250,
             "original DEV label distribution differs")
    cal, hold = _split(rows)
    _require(len(cal) == 300 and len(hold) == 200 and
             len({x["case_id"] for x in cal} & {x["case_id"] for x in hold}) == 0,
             "frozen partition drift")
    for group in (cal,hold):
        positive=sum(x["gold_same"] for x in group)
        _require(MIN_CLASS_SUPPORT <= positive <=
                 len(group)-MIN_CLASS_SUPPORT,
                 "frozen partition insufficient class supports")
    _require(summary.get("n_original_dev") == 500 and
             summary.get("n_calibration") == CALIBRATION_COUNT and
             summary.get("n_dev_audit") == AUDIT_COUNT and
             summary.get("partition_salt") == SALT and
             summary.get("calibration_case_ids_sha256") ==
             _digest([x["case_id"] for x in cal]) and
             summary.get("audit_case_ids_sha256") ==
             _digest([x["case_id"] for x in hold]),
             "source/calibration group identities altered")
    policy=summary.get("policy",{})
    _require(policy.get("grid") == list(GRID) and
             policy.get("min_selected") == MIN_SELECTED and
             policy.get("min_positive_support") == MIN_POSITIVE_SUPPORT and
             policy.get("max_false_discovery_fraction") == MAX_FALSE_DISCOVERY,
             "calibration guard parameters changed")
    curve = tuple({
        "cutoff":float(c), "tp":sum(x["gold_same"] and x["dev_score"] >= c for x in cal),
        "fp":sum(not x["gold_same"] and x["dev_score"] >= c for x in cal),
        "positive_total":sum(x["gold_same"] for x in cal),
        "negative_total":sum(not x["gold_same"] for x in cal),
    } for c in GRID)
    _require(policy.get("candidate_curve") == list(curve),
             "original full ten-cutoff curve has changed")
    candidates = [
        c for c in curve if c["tp"] + c["fp"] >= MIN_SELECTED and
        c["tp"] >= MIN_POSITIVE_SUPPORT and
        c["fp"] / (c["tp"]+c["fp"]) <= MAX_FALSE_DISCOVERY
    ]
    chosen = max(candidates, key=lambda c: (
        c["tp"], c["tp"]/(c["tp"]+c["fp"]), c["cutoff"]
    ))["cutoff"] if candidates else None
    reason = ("selected_calibration_policy" if chosen is not None
              else "no_qualified_positive_cutoff")
    _require(policy.get("chosen_cutoff") == chosen and
             policy.get("reason") == reason,
             "selected cutoff does not follow original calibration curve")
    frozen = tuple((float(x["dev_score"]), x["gold_same"]) for x in cal)
    _require(policy.get("observations_sha256") == _digest(frozen),
             "original calibration score/label observations differ")
    _require(summary.get("full_trace_sha256") == ORIGINAL_TRACE_SHA256 and
             _digest(traces) == ORIGINAL_TRACE_SHA256,
             "complete original DEV-only trace digest differs")
    _require(set(traces) == {"study", "calibration", "audit"} and
             set(traces["calibration"]) == set(ARMS) and
             set(traces["audit"]) == set(ARMS),
             "missing/extra trace arms")
    all_metrics={}
    for section, rows in (("calibration",cal),("audit",hold)):
        selected_cutoffs = {
            "WSD014_baseline": BASELINE_CUTOFF,
            "always_abstain": None,
            "positive_only_guard": chosen,
        }
        section_report={}
        for arm in ARMS:
            records=traces[section][arm]
            _require(type(records) is list and len(records) == len(rows),
                     "incomplete original trace")
            cutoff=selected_cutoffs[arm]
            for observation, source in zip(records,rows):
                expected=(True if cutoff is not None and
                          source["dev_score"] >= cutoff else None)
                _require(type(observation) is dict and
                         set(observation) ==
                         {"case_id","gold_same","dev_score","positive_decision","arm"}
                         and observation["case_id"] == source["case_id"] and
                         observation["gold_same"] is source["gold_same"] and
                         observation["dev_score"] == source["dev_score"] and
                         observation["arm"] == arm and
                         observation["positive_decision"] is expected,
                         "false, missing or forged positive-only decision")
            actual = _count(rows,cutoff)
            _require(summary.get(section+"_metrics",{}).get(arm) == actual,
                     "altered "+section+" aggregate quality metrics")
            section_report[arm]=actual
        all_metrics[section]=section_report
    baseline=all_metrics["audit"]["WSD014_baseline"]
    challenger=all_metrics["audit"]["positive_only_guard"]
    accepted = bool(chosen is not None and
        challenger["positive_selected"] >= SUCCESS_AUDIT_MIN_SELECTED and
        baseline["selected_precision"] is not None and
        challenger["selected_precision"] is not None and
        challenger["selected_precision"] >=
        baseline["selected_precision"] + SUCCESS_AUDIT_MIN_PRECISION_GAIN)
    _require(summary.get("audit_success_criterion_met") is accepted and
             summary.get("not_production_released") is True and
             summary.get("audit_success_min_selected") == SUCCESS_AUDIT_MIN_SELECTED and
             summary.get("audit_success_min_precision_gain") ==
             SUCCESS_AUDIT_MIN_PRECISION_GAIN,
             "unapproved model release or audit success claim")
    return {
        "status":"pass", "source":"WSD015 500 DEV only",
        "calibration_n":len(cal), "audit_n":len(hold),
        "chosen_cutoff":chosen,
        "baseline_audit_tp":baseline["tp"], "baseline_audit_fp":baseline["fp"],
        "candidate_audit_tp":challenger["tp"], "candidate_audit_fp":challenger["fp"],
        "candidate_audit_selected_precision":challenger["selected_precision"],
        "audit_success_criterion_met":accepted,
        "publisher_test_cases_parsed":0,
    }


if __name__ == "__main__":
    print(json.dumps(audit(
        json.loads(SUMMARY.read_text(encoding="utf-8")),
        json.loads(TRACES.read_text(encoding="utf-8"))),
        sort_keys=True, separators=(",", ":"), allow_nan=False))
