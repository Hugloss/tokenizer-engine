"""Independent, no-publisher Swedish WSD015 source/decision auditor.

This auditor never downloads SweWiC, reuses TEST labels for policy fitting,
or logs original sentences. It verifies the immutable original run's DEV
threshold sweep, 1,500 complete decisions, full/999-clean confusion and
exact paired arithmetic from published Boolean evidence alone.
"""

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from experiments.swewic_evaluation.inspect_publisher_zip import ZIP_SHA256, MEMBER_SHA256
from experiments.swewic_recall_guard.evaluate import (
    BASELINE_CUTOFF, BASELINE_CLEAN_CORRECT, BASELINE_DEV_CORRECT,
    BASELINE_FULL_CORRECT, BASELINE_ROUTER_CORRECT, MAX_DEV_ACCURACY_LOSS,
    MIN_DEV_NEGATIVE_CORRECT, MIN_DEV_TRUE_POSITIVE_GAIN, POLICIES,
    SOURCE_PATHS, SOURCE_SCOPE, STUDY, THRESHOLDS, _hash, _paired,
)
from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.recall_guard import choose_guarded_recall

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NUMERIC = HERE / "receipt_WSD015.json"
CASES = HERE / "receipt_WSD015_cases.json"
ORIGINAL_HEAD = "05fdc2e5477cbb564f974402c1c38ade5343d350"
ORIGINAL_RUN = 49475044502
ORIGINAL_DEV_DIGEST = "8c3cdee0d917c227094c9ca7910b03320c0870cbd55c4983dca8c015e6da8eb9"
ORIGINAL_TEST_DIGEST = "e0eb2338775f6a3568f58f630d233e28713cb501fe58c71438e6ec6d5c9d7d0b"
WSD014_TRAIN_IDF_SHA = "53b4923912c811461ce2881a02688601d4a90fd3a1125489000372048f3fd98c"


def _require(condition, what):
    if not condition:
        raise ValueError("WSD015 original evidence rejected: " + what)


def _records(rows, split, expected_n, expected_pos, *, include_dev_scores):
    _require(type(rows) is list and len(rows) == expected_n,
             "wrong original " + split + " denominator")
    positives = 0
    for i, row in enumerate(rows, 1):
        keys = {"case_id", "gold_same", "decisions"}
        if include_dev_scores:
            keys.add("dev_score")
        _require(type(row) is dict and set(row) == keys,
                 "unapproved original trace fields")
        _require(row["case_id"] == f"{split}:{i}", "wrong case ID or source order")
        _require(type(row["gold_same"]) is bool, "invalid gold type")
        positives += int(row["gold_same"])
        decisions = row["decisions"]
        _require(type(decisions) is dict and set(decisions) == set(POLICIES)
                 and all(type(value) is bool for value in decisions.values()),
                 "missing or altered Boolean predictions")
        if include_dev_scores:
            value = row["dev_score"]
            _require(type(value) in (float, int) and not isinstance(value, bool)
                     and 0 <= value <= 1, "invalid DEV-only score")
    _require(positives == expected_pos, "original source label balance changed")


def _counts(rows, policy):
    tp = sum(row["gold_same"] and row["decisions"][policy] for row in rows)
    tn = sum(not row["gold_same"] and not row["decisions"][policy] for row in rows)
    fp = sum(not row["gold_same"] and row["decisions"][policy] for row in rows)
    fn = sum(row["gold_same"] and not row["decisions"][policy] for row in rows)
    return {
        "total": len(rows),
        "selected": len(rows),
        "abstained": 0,
        "correct": tp + tn,
        "errors": fp + fn,
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "true_positive_recall": tp / (tp + fn),
        "negative_specificity": tn / (tn + fp),
        "balanced_accuracy": .5 * (tp / (tp + fn) + tn / (tn + fp)),
        "precision_same": tp / (tp + fp) if tp + fp else None,
        "f1_same": (2 * tp / (2 * tp + fp + fn)
                    if 2 * tp + fp + fn else None),
        "f2_same": (5 * tp / (5 * tp + 4 * fn + fp)
                    if 5 * tp + 4 * fn + fp else None),
    }


def _check_numeric_metrics(rows, reported, name):
    for policy in POLICIES:
        expected = _counts(rows, policy)
        observed = reported[policy]
        for field, numeric in expected.items():
            _require(observed.get(field) == numeric,
                     f"wrong {name}/{policy}/{field} original metric")


def _check_paired(rows, reported, *, scope):
    # Rebuild typed source-compatible binary records without loading
    # publisher words. _paired validates source and exact discordance.
    typed = tuple(PairOutcome(row["case_id"], row["gold_same"], None)
                  for row in rows)
    decisions = {name: tuple(row["decisions"][name] for row in rows)
                 for name in POLICIES}
    recomputed = _paired(typed, decisions, scope=scope)
    _require(recomputed == reported, "incorrect exact paired numeric receipt")


def audit(summary, traces, *, root: Path = ROOT):
    _require(type(summary) is dict and type(traces) is dict,
             "two separate original archive objects required")
    _require(summary.get("study") == STUDY and traces.get("study") == STUDY and
             summary.get("scope") == SOURCE_SCOPE,
             "wrong research scope")
    _require(summary.get("source_zip_sha256") == ZIP_SHA256 and
             summary.get("source_member_sha256") == MEMBER_SHA256,
             "publisher source hash/version changed")
    _require(summary.get("original_git_head") == ORIGINAL_HEAD and
             summary.get("original_run_id") == ORIGINAL_RUN and
             summary.get("model_promoted_to_default") is False,
             "unverified source run or forbidden model promotion")
    for path in SOURCE_PATHS:
        expected = summary.get("source_code_sha256", {}).get(path)
        _require(type(expected) is str and
                 sha256((root / path).read_bytes()).hexdigest() == expected,
                 "code or protocol changed after original numerical measurement")
    _require(summary.get("WSD014_feature_inventory_sha256") == WSD014_TRAIN_IDF_SHA and
             summary.get("train_only_idf_vocabulary_size") == 37473,
             "historical train-only character feature identity changed")
    _require((summary.get("training_pair_count"),
              summary.get("development_pair_count"),
              summary.get("full_test_pair_count"),
              summary.get("exact_clean_test_pair_count"),
              summary.get("router_eligible_clean_test_pair_count")) ==
             (4486, 500, 1000, 999, 997), "original source cohort changed")
    _require(traces.get("dev_trace_sha256") == summary.get("dev_trace_sha256") ==
             ORIGINAL_DEV_DIGEST and
             traces.get("test_trace_sha256") == summary.get("test_trace_sha256") ==
             ORIGINAL_TEST_DIGEST,
             "original immutable numerical trace identity changed")
    dev = traces.get("dev")
    test = traces.get("test")
    _records(dev, "dev", 500, 250, include_dev_scores=True)
    _records(test, "test", 1000, 500, include_dev_scores=False)
    _require(_hash(dev) == ORIGINAL_DEV_DIGEST and
             _hash(test) == ORIGINAL_TEST_DIGEST,
             "original per-case trace digest differs")

    policy = summary.get("policy", {})
    _require(policy.get("thresholds") == list(THRESHOLDS) and
             policy.get("baseline_cutoff") == BASELINE_CUTOFF and
             policy.get("min_negative_correct") == MIN_DEV_NEGATIVE_CORRECT and
             policy.get("max_correct_loss") == MAX_DEV_ACCURACY_LOSS and
             policy.get("min_true_positive_gain") == MIN_DEV_TRUE_POSITIVE_GAIN and
             policy.get("source_sha256") == MEMBER_SHA256["dev"],
             "frozen DEV threshold guard changed")
    selected = choose_guarded_recall(
        ((row["dev_score"], row["gold_same"]) for row in dev),
        scope="dev", source_sha256=MEMBER_SHA256["dev"],
        thresholds=THRESHOLDS,
        baseline_cutoff=BASELINE_CUTOFF,
        min_negative_correct=MIN_DEV_NEGATIVE_CORRECT,
        max_correct_loss=MAX_DEV_ACCURACY_LOSS,
        min_true_positive_gain=MIN_DEV_TRUE_POSITIVE_GAIN,
    )
    _require(selected.observations_sha256 == policy.get("observations_sha256")
             and policy.get("dev_threshold_sweep") ==
             [asdict(x) for x in selected.sweep] and
             policy.get("admitted") is selected.admitted and
             policy.get("reason") == selected.reason and
             policy.get("selected_cutoff") == selected.cutoff,
             "DEV-only selection or original sweep differs")
    for row in dev:
        _require(row["decisions"]["baseline"] is (row["dev_score"] >= BASELINE_CUTOFF)
                 and row["decisions"]["guarded"] is
                 (row["dev_score"] >= selected.cutoff),
                 "DEV source score does not reproduce original prediction")
    _check_numeric_metrics(dev, summary["dev_metrics"], "dev")
    _require(_counts(dev, "baseline")["correct"] == BASELINE_DEV_CORRECT,
             "WSD014 DEV reference not reproduced")
    _check_numeric_metrics(test, summary["test_metrics"]["full_test"], "full_test")
    _check_paired(test, summary["paired"]["full_test"], scope="WSD015:full_test")
    clean = [row for row in test if row["case_id"] != "test:455"]
    _require(len(clean) == 999, "known original clean cohort changed")
    _check_numeric_metrics(clean, summary["test_metrics"]["clean_test"], "clean_test")
    _check_paired(clean, summary["paired"]["clean_test"], scope="WSD015:clean_test")
    _require(_counts(test, "baseline")["correct"] == BASELINE_FULL_CORRECT and
             _counts(clean, "baseline")["correct"] == BASELINE_CLEAN_CORRECT,
             "WSD014 original TEST reference not reproduced")
    _require(summary["test_metrics"]["router_eligible_clean_test"]["baseline"]["correct"] ==
             BASELINE_ROUTER_CORRECT and
             summary["test_metrics"]["router_eligible_clean_test"]["baseline"]["total"] == 997,
             "router-compatible source view reference changed")
    # The complete test trace intentionally does not store publisher source
    # spans. Eligibility of the 997-row subset is NOT independently auditable
    # from redacted decision-only evidence, and must not be claimed as such.
    return {
        "status": "pass",
        "scope": SOURCE_SCOPE,
        "dev": len(dev),
        "test_full": len(test),
        "test_primary_clean": len(clean),
        "baseline_clean_correct": _counts(clean, "baseline")["correct"],
        "guarded_clean_correct": _counts(clean, "guarded")["correct"],
        "baseline_same_recall": _counts(clean, "baseline")["true_positive_recall"],
        "guarded_same_recall": _counts(clean, "guarded")["true_positive_recall"],
        "guarded_specificity": _counts(clean, "guarded")["negative_specificity"],
        "selected_cutoff": selected.cutoff,
        "guard_admitted_on_DEV": selected.admitted,
        "test_guard_below_80_percent": _counts(clean, "guarded")["negative_specificity"] < .80,
        "warning": "997 router-compatible eligibility not independently audited without publisher offsets",
    }


if __name__ == "__main__":
    print(json.dumps(audit(json.loads(NUMERIC.read_text(encoding="utf-8")),
                           json.loads(CASES.read_text(encoding="utf-8"))),
                     sort_keys=True, separators=(",", ":"), allow_nan=False))
