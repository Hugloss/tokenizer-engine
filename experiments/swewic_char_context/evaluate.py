"""WSD014: one frozen train/dev/test Swedish WiC source evaluation.

The original WSD006 baseline is verified before any new test comparison.
Test labels were already viewed historically; outcomes are *exploratory*,
not prospective unseen-test semantic superiority evidence.
"""

from hashlib import sha256
import json
from pathlib import Path
import platform

from experiments.swewic_prediction.baselines import (
    ContextFeatureCompiler, choose_threshold,
)
from experiments.swewic_prediction.run_real import (
    _metrics, load_source, pin_two_cores,
)
from experiments.swewic_char_context.model import CharContextCompiler
from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    compare_binary_evaluations, prepare_binary_evaluation,
)

CANDIDATES = ("word_idf", "char_idf", "blend_50_50")
GRID = tuple(round(i * .05, 2) for i in range(21))
BASELINE_EXPECTED_DEV = 273
BASELINE_EXPECTED_FULL = 543
BASELINE_EXPECTED_CLEAN = 542
PROMOTION_DEV_MINIMUM_IMPROVEMENT = 5
PROTOCOL = "experiments/swewic_char_context/PROTOCOL_WSD014.md"
SOURCES = ("experiments/swewic_char_context/model.py",
           "experiments/swewic_char_context/evaluate.py",
           "experiments/swewic_char_context/PROTOCOL_WSD014.md")


def _scores(cases, word_compiler, char_compiler):
    """Reuse the already-prepared original words for every declared arm."""
    output = {name: [] for name in CANDIDATES}
    for item in cases:
        word = word_compiler.pair_features(item)[1]
        char = char_compiler.score_pair(item)
        output["word_idf"].append(word)
        output["char_idf"].append(char)
        output["blend_50_50"].append(.5 * (word + char))
    return {name: tuple(values) for name, values in output.items()}


def _decisions(scores, thresholds):
    return {name: tuple(value >= thresholds[name] for value in scores[name])
            for name in CANDIDATES}


def _selected(dev_accuracies: dict[str, int]) -> tuple[str, bool]:
    """Strictly dev-only selection, tie preferring the fixed blended arm."""
    if set(dev_accuracies) != set(CANDIDATES):
        raise ValueError("invalid candidate inventory")
    for value in dev_accuracies.values():
        if type(value) is not int or not 0 <= value <= 500:
            raise ValueError("invalid dev-only score")
    challenger = max(("char_idf", "blend_50_50"),
                     key=lambda name: (dev_accuracies[name],
                                       int(name == "blend_50_50")))
    promote = (dev_accuracies[challenger] -
               dev_accuracies["word_idf"] >= PROMOTION_DEV_MINIMUM_IMPROVEMENT)
    return challenger, promote


def _paired(cases, decisions, *, scope):
    if not cases:
        raise ValueError("empty paired cohort")
    prepared = {
        name: prepare_binary_evaluation((
            PairOutcome(item.case_id, item.gold_same, decisions[name][i])
            for i, item in enumerate(cases)
        ), scope)
        for name in CANDIDATES
    }
    output = {}
    for name in ("char_idf", "blend_50_50"):
        pair = compare_binary_evaluations(prepared["word_idf"], prepared[name])
        output[name] = {
            "total": pair.total,
            "both_correct": pair.both_correct,
            "both_wrong": pair.both_wrong,
            "baseline_only_correct": pair.first_only_correct,
            "candidate_only_correct": pair.second_only_correct,
            "candidate_minus_baseline_correct": pair.net_second_minus_first,
            "paired_discordants": pair.paired_discordant_count,
            "p_two_sided_exact": pair.exact_two_sided_p_float,
            "p_exact_numerator": str(pair.exact_two_sided_p.numerator),
            "p_exact_denominator": str(pair.exact_two_sided_p.denominator),
            "gold_sha256": pair.first_gold_sha256,
            "baseline_decisions_sha256": pair.first_decision_sha256,
            "candidate_decisions_sha256": pair.second_decision_sha256,
        }
    return output


def evaluate():
    cores = pin_two_cores()
    publisher, splits, audit = load_source()
    train, dev, test = (splits[x] for x in ("train", "dev", "test"))
    if (train.size, dev.size, test.size) != (4486, 500, 1000):
        raise ValueError("unexpected fixed publisher size")
    if len(audit.clean_test_case_ids) != 999 or len(
            audit.router_eligible_clean_test_case_ids) != 997:
        raise ValueError("source leakage inventory changed")
    word_compiler = ContextFeatureCompiler(train)
    char_compiler = CharContextCompiler(train, word_compiler)

    # Development-only phase; no test score or label may determine policy.
    dev_scores = _scores(dev.cases, word_compiler, char_compiler)
    choices = {
        name: choose_threshold(dev, dev_scores[name], grid=GRID)
        for name in CANDIDATES
    }
    thresholds = {name: choices[name][0] for name in CANDIDATES}
    dev_accuracy = {
        name: sum((score >= thresholds[name]) is item.gold_same
                  for score, item in zip(dev_scores[name], dev.cases))
        for name in CANDIDATES
    }
    if (dev_accuracy["word_idf"] != BASELINE_EXPECTED_DEV or
            thresholds["word_idf"] != .05):
        raise ValueError("WSD006 frozen word IDF development baseline did not replay")
    selected_challenger, eligible = _selected(dev_accuracy)

    # All model decisions and cutoffs are frozen before evaluating test.
    test_scores = _scores(test.cases, word_compiler, char_compiler)
    dev_decisions = _decisions(dev_scores, thresholds)
    test_decisions = _decisions(test_scores, thresholds)

    groups = {
        "full_test": set(item.case_id for item in test.cases),
        "clean_test": set(audit.clean_test_case_ids),
        "router_eligible_clean_test":
            set(audit.router_eligible_clean_test_case_ids),
    }
    results, paired = {}, {}
    for view, ids in groups.items():
        subset = tuple(item for item in test.cases if item.case_id in ids)
        positions = [i for i, item in enumerate(test.cases) if item.case_id in ids]
        decisions = {name: tuple(test_decisions[name][i] for i in positions)
                     for name in CANDIDATES}
        results[view] = {name: _metrics(subset, decisions[name])
                         for name in CANDIDATES}
        paired[view] = _paired(subset, decisions, scope="WSD014:" + view)

    if (results["full_test"]["word_idf"]["correct"] != BASELINE_EXPECTED_FULL or
            results["clean_test"]["word_idf"]["correct"] != BASELINE_EXPECTED_CLEAN):
        raise ValueError("WSD006 frozen word-IDF test results did not replay")
    dev_metrics = {name: _metrics(dev.cases, dev_decisions[name])
                   for name in CANDIDATES}
    # Labels and decisions only: original publisher text never leaves source.
    complete_dev = [
        {"case_id": item.case_id, "gold_same": item.gold_same,
         "decisions": {name: dev_decisions[name][i] for name in CANDIDATES}}
        for i, item in enumerate(dev.cases)
    ]
    complete_test = [
        {"case_id": item.case_id, "gold_same": item.gold_same,
         "decisions": {name: test_decisions[name][i] for name in CANDIDATES}}
        for i, item in enumerate(test.cases)
    ]
    def trace_digest(rows):
        return sha256(json.dumps(rows, sort_keys=True,
                                 ensure_ascii=False, separators=(",", ":"),
                                 allow_nan=False).encode("utf-8")).hexdigest()
    root = Path(__file__).resolve().parents[2]
    output = {
        "study": "WSD014_train_only_character_context_WiC",
        "scope": "real_publisher_post_existing_test_exploratory_not_independent",
        "source": "SweWiC 2.0 Bouma 2023 DOI 10.23695/cxtk-xe95",
        "source_zip_sha256": publisher["zip_sha256"],
        "source_member_sha256": publisher["member_sha256"],
        "clean_test_count": len(groups["clean_test"]),
        "router_eligible_test_count": len(groups["router_eligible_clean_test"]),
        "cpu_affinity": list(cores),
        "python": platform.python_version(),
        "protocol": PROTOCOL,
        "code_sha256": {
            path: sha256((root / path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "word_inventory_sha256": word_compiler.feature_inventory_sha256,
        "char_inventory_sha256": char_compiler.feature_inventory_sha256,
        "char_idf_vocabulary_size": len(char_compiler.idf),
        "train_only_occurrences": char_compiler.training_occurrences,
        "grid": list(GRID),
        "thresholds": thresholds,
        "dev_correct": dev_accuracy,
        "dev_metrics": dev_metrics,
        "test_metrics": results,
        "paired": paired,
        "dev_selected_challenger": selected_challenger,
        "dev_promotion_gate_passed": eligible,
        "operational_default": selected_challenger if eligible else "word_idf",
        "complete_dev_trace_sha256": trace_digest(complete_dev),
        "complete_test_trace_sha256": trace_digest(complete_test),
        "complete_dev_trace": complete_dev,
        "complete_test_trace": complete_test,
        "limitations": [
            "test has already been observed by earlier WSD006/WSD007 work",
            "source train Wiktionary versus dev/test SALDO domain shift",
            "exact pair leakage removed only in primary 999-case clean view",
            "source/lemma disjointness is not established",
            "binary WiC label is not a per-occurrence sense ID or synonym",
            "nothing here measures compound/metaphor interpretation accuracy",
        ],
    }
    return output


if __name__ == "__main__":
    print("WSD014_JSON=" + json.dumps(
        evaluate(), ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ))
