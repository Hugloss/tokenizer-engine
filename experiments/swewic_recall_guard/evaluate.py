"""WSD015: one preregistered real SweWiC recall-vs-false-match tradeoff.

WSD014 train-only character features and source pin are unchanged.
All policy fitting uses DEV labels, never TEST labels. Since these TEST
labels were observed in prior WSD006/WSD014 studies, results remain
explicitly exploratory post-existing-test evidence.
"""

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform

from experiments.swewic_prediction.baselines import ContextFeatureCompiler
from experiments.swewic_prediction.run_real import _metrics, load_source, pin_two_cores
from experiments.swewic_char_context.model import CharContextCompiler
from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    compare_binary_evaluations, prepare_binary_evaluation,
)
from tokenizer_engine.recall_guard import choose_guarded_recall

STUDY = "WSD015_guarded_swedish_WiC_same_sense_recall"
SOURCE_SCOPE = "original_publisher_post_existing_test_exploratory_not_independent"
PROTOCOL = "experiments/swewic_recall_guard/PROTOCOL_WSD015.md"
SOURCE_PATHS = (
    "src/tokenizer_engine/recall_guard.py",
    "experiments/swewic_recall_guard/evaluate.py",
    PROTOCOL,
)
ORIGINAL_WSD014_FEATURE_SHA256 = "53b4923912c811461ce2881a02688601d4a90fd3a1125489000372048f3fd98c"
THRESHOLDS = tuple(round(i * .005, 3) for i in range(21))
BASELINE_CUTOFF = .05
MIN_DEV_NEGATIVE_CORRECT = 200
MAX_DEV_ACCURACY_LOSS = 10
MIN_DEV_TRUE_POSITIVE_GAIN = 10
BASELINE_DEV_CORRECT = 285
BASELINE_FULL_CORRECT = 570
BASELINE_CLEAN_CORRECT = 569
BASELINE_ROUTER_CORRECT = 567
POLICIES = ("baseline", "guarded")


def _hash(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def _confusion(cases, decisions: tuple[bool, ...]) -> dict:
    if len(cases) != len(decisions):
        raise ValueError("fixed case and selected decision counts must agree")
    report = _metrics(cases, decisions)
    p = sum(item.gold_same for item in cases)
    n = len(cases) - p
    if not p or not n:
        raise ValueError("both original gold classes required")
    tp, tn, fp, fn = (report[key] for key in ("tp", "tn", "fp", "fn"))
    report["true_positive_recall"] = tp / p
    report["negative_specificity"] = tn / n
    report["balanced_accuracy"] = (tp / p + tn / n) / 2
    report["precision_same"] = tp / (tp + fp) if tp + fp else None
    report["f1_same"] = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    report["f2_same"] = 5 * tp / (5 * tp + 4 * fn + fp) if 5 * tp + 4 * fn + fp else None
    return report


def _paired(cases, decisions: dict[str, tuple[bool, ...]], *, scope: str) -> dict:
    old = prepare_binary_evaluation(
        (PairOutcome(case.case_id, case.gold_same, decisions["baseline"][i])
         for i, case in enumerate(cases)), scope)
    new = prepare_binary_evaluation(
        (PairOutcome(case.case_id, case.gold_same, decisions["guarded"][i])
         for i, case in enumerate(cases)), scope)
    comparison = compare_binary_evaluations(old, new)
    return {
        "total": comparison.total,
        "both_correct": comparison.both_correct,
        "both_wrong": comparison.both_wrong,
        "baseline_only_correct": comparison.first_only_correct,
        "guarded_only_correct": comparison.second_only_correct,
        "guarded_minus_baseline_correct": comparison.net_second_minus_first,
        "discordant": comparison.paired_discordant_count,
        "two_sided_exact_p": comparison.exact_two_sided_p_float,
        "exact_p_numerator": str(comparison.exact_two_sided_p.numerator),
        "exact_p_denominator": str(comparison.exact_two_sided_p.denominator),
        "gold_sha256": comparison.first_gold_sha256,
        "baseline_decisions_sha256": comparison.first_decision_sha256,
        "guarded_decisions_sha256": comparison.second_decision_sha256,
    }


def _traces(cases, scores, decisions, *, split: str):
    """Retain numeric DEV evidence for independent selection replay; no TEST scores."""
    if scores is not None and len(scores) != len(cases):
        raise ValueError("DEV score evidence count differs from source")
    rows = []
    for i, case in enumerate(cases):
        if not case.case_id.startswith(split + ":"):
            raise ValueError("wrong original publisher split identity")
        entry = {
            "case_id": case.case_id,
            "gold_same": case.gold_same,
            "decisions": {name: decisions[name][i] for name in POLICIES},
        }
        if scores is not None:
            entry["dev_score"] = scores[i]
        rows.append(entry)
    return rows


def evaluate():
    cores = pin_two_cores()
    publisher, splits, audit = load_source()
    train, dev, test = (splits[key] for key in ("train", "dev", "test"))
    if (train.size, dev.size, test.size) != (4486, 500, 1000) or (
            len(audit.clean_test_case_ids),
            len(audit.router_eligible_clean_test_case_ids)) != (999, 997):
        raise ValueError("frozen publisher source/cohort identities changed")
    words = ContextFeatureCompiler(train)
    chars = CharContextCompiler(train, words)
    if (chars.feature_inventory_sha256 != ORIGINAL_WSD014_FEATURE_SHA256 or
            len(chars.idf) != 37473 or chars.training_occurrences != 8972):
        raise ValueError("original WSD014 train-only feature inventory differs")

    # DEV-only fit: original source has 250 positive/250 negative pairs.
    dev_scores = tuple(chars.score_pair(item) for item in dev.cases)
    dev_gold = tuple(item.gold_same for item in dev.cases)
    guarded = choose_guarded_recall(
        zip(dev_scores, dev_gold),
        scope="dev",
        source_sha256=dev.source_sha256,
        thresholds=THRESHOLDS,
        baseline_cutoff=BASELINE_CUTOFF,
        min_negative_correct=MIN_DEV_NEGATIVE_CORRECT,
        max_correct_loss=MAX_DEV_ACCURACY_LOSS,
        min_true_positive_gain=MIN_DEV_TRUE_POSITIVE_GAIN,
    )
    if (guarded.baseline.correct != BASELINE_DEV_CORRECT or
            guarded.baseline.positives != 250 or
            guarded.baseline.negatives != 250):
        raise ValueError("original WSD014 baseline DEV accuracy failed replay")
    selected_cutoff = guarded.cutoff  # policy frozen before TEST

    def choice(scores):
        return {
            "baseline": tuple(s >= BASELINE_CUTOFF for s in scores),
            "guarded": tuple(s >= selected_cutoff for s in scores),
        }

    dev_decisions = choice(dev_scores)
    dev_metrics = {name: _confusion(dev.cases, dev_decisions[name])
                   for name in POLICIES}
    # TEST computation cannot alter selected_cutoff, character IDF, or policy.
    test_scores = tuple(chars.score_pair(item) for item in test.cases)
    test_decisions = choice(test_scores)
    views = {
        "full_test": {item.case_id for item in test.cases},
        "clean_test": set(audit.clean_test_case_ids),
        "router_eligible_clean_test": set(audit.router_eligible_clean_test_case_ids),
    }
    test_metrics, paired = {}, {}
    for view, ids in views.items():
        positions = [i for i, item in enumerate(test.cases) if item.case_id in ids]
        cohort = tuple(test.cases[i] for i in positions)
        choices = {name: tuple(test_decisions[name][i] for i in positions)
                   for name in POLICIES}
        test_metrics[view] = {name: _confusion(cohort, choices[name])
                              for name in POLICIES}
        paired[view] = _paired(cohort, choices, scope="WSD015:" + view)

    if (test_metrics["full_test"]["baseline"]["correct"] != BASELINE_FULL_CORRECT or
            test_metrics["clean_test"]["baseline"]["correct"] != BASELINE_CLEAN_CORRECT or
            test_metrics["router_eligible_clean_test"]["baseline"]["correct"] !=
            BASELINE_ROUTER_CORRECT):
        raise ValueError("WSD014 original baseline test decisions not reproduced")
    dev_trace = _traces(dev.cases, dev_scores, dev_decisions, split="dev")
    test_trace = _traces(test.cases, None, test_decisions, split="test")
    root = Path(__file__).resolve().parents[2]
    summary = {
        "study": STUDY,
        "scope": SOURCE_SCOPE,
        "protocol": PROTOCOL,
        "source_zip_sha256": publisher["zip_sha256"],
        "source_member_sha256": publisher["member_sha256"],
        "source_code_sha256": {
            name: sha256((root / name).read_bytes()).hexdigest()
            for name in SOURCE_PATHS
        },
        "python": platform.python_version(),
        "cpu_affinity": list(cores),
        "training_pair_count": train.size,
        "development_pair_count": dev.size,
        "full_test_pair_count": test.size,
        "exact_clean_test_pair_count": len(views["clean_test"]),
        "router_eligible_clean_test_pair_count": len(views["router_eligible_clean_test"]),
        "WSD014_feature_inventory_sha256": chars.feature_inventory_sha256,
        "train_only_idf_vocabulary_size": len(chars.idf),
        "policy": {
            "thresholds": list(THRESHOLDS),
            "baseline_cutoff": BASELINE_CUTOFF,
            "min_negative_correct": MIN_DEV_NEGATIVE_CORRECT,
            "max_correct_loss": MAX_DEV_ACCURACY_LOSS,
            "min_true_positive_gain": MIN_DEV_TRUE_POSITIVE_GAIN,
            "admitted": guarded.admitted,
            "reason": guarded.reason,
            "selected_cutoff": selected_cutoff,
            "observations_sha256": guarded.observations_sha256,
            "source_sha256": guarded.source_sha256,
            "dev_threshold_sweep": [asdict(row) for row in guarded.sweep],
        },
        "dev_metrics": dev_metrics,
        "test_metrics": test_metrics,
        "paired": paired,
        "dev_trace_sha256": _hash(dev_trace),
        "test_trace_sha256": _hash(test_trace),
        "warnings": [
            "test labels seen in earlier WSD006 and WSD014 studies",
            "source and lemma disjointness not established",
            "development admission is not a calibrated population risk guarantee",
            "this is binary same-sense WiC, not compound, synonym or figurative accuracy",
            "no operational default or lexicon rewriting was changed",
        ],
    }
    traces = {
        "study": STUDY,
        "dev_trace_sha256": summary["dev_trace_sha256"],
        "test_trace_sha256": summary["test_trace_sha256"],
        "dev": dev_trace,
        "test": test_trace,
    }
    return summary, traces


if __name__ == "__main__":
    summary, traces = evaluate()
    print("WSD015_SUMMARY_JSON=" + json.dumps(
        summary, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
        allow_nan=False))
    print("WSD015_TRACES_JSON=" + json.dumps(
        traces, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
        allow_nan=False))
