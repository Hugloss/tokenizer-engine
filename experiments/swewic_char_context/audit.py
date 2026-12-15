"""Independent, corpus-free auditor of original WSD014 numeric receipts.

Consumes ONLY public source hashes, case IDs, Boolean labels/predictions,
and aggregate outputs. Never downloads Swedish publisher text, fits a model,
or changes a threshold after the original test run.
"""

from hashlib import sha256
import json
from pathlib import Path

from experiments.swewic_char_context.evaluate import (
    BASELINE_EXPECTED_CLEAN, BASELINE_EXPECTED_DEV, BASELINE_EXPECTED_FULL,
    CANDIDATES, GRID, SOURCES, _paired, _selected,
)
from experiments.swewic_evaluation.inspect_publisher_zip import ZIP_SHA256, MEMBER_SHA256
from tokenizer_engine.context_pair import PairOutcome

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
SUMMARY = HERE / "receipt_WSD014_summary.json"
TRACES = HERE / "receipt_WSD014_cases.json"
VIEW_COUNT = {"full_test": 1000, "clean_test": 999}
TEST_DUPLICATE_ID = "test:455"
RUN_ID = 49471900037
SOURCE_HEAD = "ee16f8445d93d5bd793ca0672b7bdd63c4457177"


def _require(condition, what):
    if not condition:
        raise ValueError("WSD014 audit: " + what)


def _digest(rows) -> str:
    return sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def _check_trace(rows, split, expected_count, expected_positive, expected_sha):
    _require(type(rows) is list and len(rows) == expected_count,
             "wrong original " + split + " denominator")
    positives = 0
    for i, row in enumerate(rows, 1):
        _require(type(row) is dict and set(row) ==
                 {"case_id", "gold_same", "decisions"},
                 "corrupt or expanded original trace schema")
        _require(row["case_id"] == f"{split}:{i}", "source ID/order mismatch")
        _require(type(row["gold_same"]) is bool, "source label not Boolean")
        positives += int(row["gold_same"])
        decisions = row["decisions"]
        _require(type(decisions) is dict and set(decisions) == set(CANDIDATES) and
                 all(type(x) is bool for x in decisions.values()),
                 "missing or altered candidate original prediction")
    _require(positives == expected_positive, "original label distribution altered")
    _require(_digest(rows) == expected_sha, "original per-case trace digest differs")


def _metrics(rows, name):
    n = len(rows)
    tp = sum(row["gold_same"] and row["decisions"][name] for row in rows)
    tn = sum(not row["gold_same"] and not row["decisions"][name] for row in rows)
    fp = sum(not row["gold_same"] and row["decisions"][name] for row in rows)
    fn = sum(row["gold_same"] and not row["decisions"][name] for row in rows)
    return {
        "total": n, "selected": n, "abstained": 0,
        "correct": tp + tn, "errors": fp + fn,
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
    }


def _check_view(rows, summary, view):
    declared = summary["test_metrics"][view]
    for name in CANDIDATES:
        observed = _metrics(rows, name)
        for key, actual in observed.items():
            _require(declared[name].get(key) == actual,
                     f"wrong {view} {name} {key}")
    pairs = _paired(
        tuple(PairOutcome(row["case_id"], row["gold_same"], None)
              for row in rows),
        {name: tuple(row["decisions"][name] for row in rows)
         for name in CANDIDATES},
        scope="WSD014:" + view,
    )
    for name in ("char_idf", "blend_50_50"):
        _require(pairs[name] == summary["paired"][view][name],
                 f"wrong {view} {name} exact paired evidence")


def audit(summary: dict, traces: dict, *, root: Path = ROOT) -> dict:
    _require(type(summary) is dict and type(traces) is dict,
             "both source-bound receipts required")
    _require(summary.get("study") == "WSD014_train_only_character_context_WiC" and
             summary.get("scope") == "real_publisher_post_existing_test_exploratory_not_independent",
             "incorrect experiment scope")
    _require(summary.get("verified_run_id") == RUN_ID and
             summary.get("verified_checkout") == SOURCE_HEAD and
             traces.get("verified_run_id") == RUN_ID,
             "wrong original verified checkout/run")
    _require(summary.get("source_zip_sha256") == ZIP_SHA256 and
             traces.get("source_zip_sha256") == ZIP_SHA256 and
             summary.get("source_member_sha256") == MEMBER_SHA256,
             "publisher source hash/version changed")
    for path in SOURCES:
        declared = summary["code_sha256"].get(path)
        _require(type(declared) is str and
                 sha256((root / path).read_bytes()).hexdigest() == declared,
                 "source code or protocol modified after original measurement")
    _require(summary.get("grid") == list(GRID) and
             summary.get("thresholds") ==
             {name: .05 for name in CANDIDATES},
             "predeclared scoring/threshold identity changed")
    _require(summary.get("char_idf_vocabulary_size") == 37473 and
             summary.get("train_only_occurrences") == 8972,
             "train-only feature inventory changed")
    _require(len(summary.get("char_inventory_sha256", "")) == 64 and
             len(summary.get("word_inventory_sha256", "")) == 64,
             "missing derived model evidence identity")
    for split, expected, positive in (("dev", 500, 250), ("test", 1000, 500)):
        key = "complete_" + split + "_trace"
        digest = "complete_" + split + "_trace_sha256"
        _require(traces.get(digest) == summary.get(digest),
                 split + " trace receipt SHA disagreement")
        _check_trace(traces.get(key), split, expected, positive, summary[digest])
    test = traces["complete_test_trace"]
    dev = traces["complete_dev_trace"]
    correct_dev = {name: _metrics(dev, name)["correct"] for name in CANDIDATES}
    _require(correct_dev == summary.get("dev_correct"),
             "dev decisions do not reproduce selection")
    _require(correct_dev["word_idf"] == BASELINE_EXPECTED_DEV and
             _metrics(test, "word_idf")["correct"] == BASELINE_EXPECTED_FULL,
             "original WSD006 baseline changed")
    challenger, eligible = _selected(correct_dev)
    _require(summary.get("dev_selected_challenger") == challenger and
             summary.get("dev_promotion_gate_passed") is eligible and
             summary.get("operational_default") ==
             (challenger if eligible else "word_idf"),
             "selection used unapproved test evidence")
    for name in CANDIDATES:
        measured = _metrics(dev, name)
        for field in measured:
            _require(summary["dev_metrics"][name].get(field) == measured[field],
                     "dev accuracy did not reproduce")
    _check_view(test, summary, "full_test")
    clean = [row for row in test if row["case_id"] != TEST_DUPLICATE_ID]
    _require(len(clean) == VIEW_COUNT["clean_test"],
             "known dev/test duplicate exclusion changed")
    _check_view(clean, summary, "clean_test")
    _require(_metrics(clean, "word_idf")["correct"] == BASELINE_EXPECTED_CLEAN,
             "original WSD006 clean baseline changed")
    # Router-eligible 997 subset cannot be reconstructed from traces alone;
    # exact eligibility required original publisher spans, intentionally not
    # stored in these public prediction receipts.
    _require(summary.get("router_eligible_test_count") == 997 and
             summary["test_metrics"]["router_eligible_clean_test"]["word_idf"]["total"] == 997,
             "router-eligible cohort identity/denominator changed")
    return {
        "status": "pass",
        "scope": summary["scope"],
        "dev": len(dev),
        "test_full": len(test),
        "test_primary_clean": len(clean),
        "baseline_clean_correct": _metrics(clean, "word_idf")["correct"],
        "char_clean_correct": _metrics(clean, "char_idf")["correct"],
        "dev_selected": challenger,
        "dev_gate_eligible": eligible,
        "warning": "997 router-eligible subset not independently audited without source spans",
    }


if __name__ == "__main__":
    print(json.dumps(audit(json.loads(SUMMARY.read_text(encoding="utf-8")),
                           json.loads(TRACES.read_text(encoding="utf-8"))),
                     sort_keys=True, separators=(",", ":"), allow_nan=False))
