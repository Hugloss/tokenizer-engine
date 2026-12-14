"""Reproduce the *fixed* WSD006 real Swedish WiC prediction experiment.

Run on the rights-reviewed original publisher ZIP in an ephemeral process.
Output preserves IDs, gold labels and all predictions but NO original
publisher sentences, focus strings, source metadata or lexical entries.
"""

from io import BytesIO
from pathlib import Path
import hashlib
import json
import os
import platform
import zipfile

from experiments.swewic_evaluation.inspect_publisher_zip import (
    acquire_public_zip, verify_zip, MEMBERS, MEMBER_SHA256,
)
from experiments.swewic_evaluation.source_preflight import (
    PUBLISHER_COUNTS, audit_splits, read_jsonl,
)
from experiments.swewic_prediction.baselines import (
    ContextFeatureCompiler, choose_selective_margin, choose_threshold,
    fit_logistic,
)
from tokenizer_engine.context_pair import PairOutcome, score_pair_outcomes


def pin_two_cores() -> tuple[int, int]:
    if not hasattr(os, "sched_getaffinity") or not hasattr(os, "sched_setaffinity"):
        raise RuntimeError("two-core benchmark prerequisite unavailable")
    cores = tuple(sorted(os.sched_getaffinity(0))[:2])
    if len(cores) != 2:
        raise RuntimeError("fewer than two available CPU cores")
    os.sched_setaffinity(0, set(cores))
    if len(os.sched_getaffinity(0)) != 2:
        raise RuntimeError("two-core affinity failed")
    return cores


def load_source():
    original = acquire_public_zip()
    source_report = verify_zip(original)  # independently pins actual ZIP/JSONL
    with zipfile.ZipFile(BytesIO(original)) as archive:
        splits = {}
        for split, name in MEMBERS.items():
            raw = archive.read(name)
            digest = hashlib.sha256(raw).hexdigest()
            if digest != MEMBER_SHA256[split]:
                raise ValueError("unexpected source member SHA256")
            splits[split] = read_jsonl(raw, split=split, expected_sha256=digest,
                                      expected_count=PUBLISHER_COUNTS[split][0])
    audits = audit_splits(splits, allow_known_overlap=True)
    if audits.unrestricted_test_qualified or len(audits.clean_test_case_ids) != 999:
        raise ValueError("source leakage inventory unexpectedly changed")
    return source_report, splits, audits


def _metrics(cases, decisions):
    if len(cases) != len(decisions):
        raise ValueError("paired model output must include every source case")
    score = score_pair_outcomes(
        PairOutcome(item.case_id, item.gold_same, predicted)
        for item, predicted in zip(cases, decisions)
    )
    tp = sum(p is True and item.gold_same for p, item in zip(decisions, cases))
    tn = sum(p is False and not item.gold_same for p, item in zip(decisions, cases))
    fp = sum(p is True and not item.gold_same for p, item in zip(decisions, cases))
    fn = sum(p is False and item.gold_same for p, item in zip(decisions, cases))
    if tp + tn + fp + fn + score.abstained != len(cases):
        raise AssertionError("case accounting violation")
    return {
        "total": score.total, "selected": score.selected,
        "abstained": score.abstained, "correct": score.correct,
        "errors": score.errors, "coverage": score.coverage,
        "selected_accuracy": score.selected_accuracy,
        "correct_overall": score.correct_overall,
        "positive": score.positive_total,
        "negative": score.negative_total,
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "selected_accuracy_wilson95": score.selected_accuracy_wilson95,
    }


def _decisions(features, probabilities, *, cosine_cutoff, logistic_cutoff,
               selective_margin):
    values = []
    for featureset, p in zip(features, probabilities):
        majority = False
        same_surface = featureset[0] >= 0.5
        cosine = featureset[1] >= cosine_cutoff
        logistic = p >= logistic_cutoff
        selective = (None if selective_margin is None or
                     abs(p-0.5)+1e-12 < selective_margin else logistic)
        values.append((majority, same_surface, cosine, logistic, selective))
    return tuple(values)


def evaluate():
    cores = pin_two_cores()
    source_receipt, parts, audit = load_source()
    train, dev, test = (parts[name] for name in ("train", "dev", "test"))
    compiler = ContextFeatureCompiler(train)
    model = fit_logistic(train, compiler)
    dev_features = tuple(compiler.pair_features(item) for item in dev.cases)
    dev_p = tuple(model.predict_proba(f) for f in dev_features)
    # All threshold decisions are frozen from DEV before test vectors or
    # their gold labels are exposed to the scoring branch.
    cosine_cutoff, dev_cosine_acc = choose_threshold(
        dev, tuple(f[1] for f in dev_features),
        grid=tuple(round(i*.05, 2) for i in range(21)))
    logistic_cutoff, dev_logistic_acc = choose_threshold(
        dev, dev_p, grid=tuple(round(i*.05, 2) for i in range(1,20)))
    margin, dev_selected, dev_unsafe = choose_selective_margin(
        dev, dev_p, logistic_cutoff)
    fit_record = {
        "model": "full_batch_fixed_7_feature_logistic",
        "train_source_sha256": model.train_source_sha256,
        "feature_inventory_sha256": model.feature_inventory_sha256,
        "model_weights": list(model.weights),
        "epochs": model.epochs,
        "learning_rate": model.learning_rate,
        "l2": model.l2,
        "training_cases": train.size,
        "training_occurrences": compiler.training_occurrences,
        "train_only_idf_vocabulary_size": len(compiler.idf),
        "dev_cases": dev.size,
        "cosine_cutoff": cosine_cutoff,
        "cosine_dev_accuracy": dev_cosine_acc,
        "logistic_cutoff": logistic_cutoff,
        "logistic_dev_accuracy": dev_logistic_acc,
        "selective_margin": margin,
        "selective_dev_selected": dev_selected,
        "selective_dev_unsafe": dev_unsafe,
    }
    fit_record["frozen_fit_sha256"] = hashlib.sha256(json.dumps(
        fit_record, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")).hexdigest()

    dev_decisions = _decisions(
        dev_features, dev_p, cosine_cutoff=cosine_cutoff,
        logistic_cutoff=logistic_cutoff, selective_margin=margin,
    )
    # Frozen fitting and validation is now complete. No test gold was used
    # to build, select, or modify any of the four fixed model families.
    test_features = tuple(compiler.pair_features(item) for item in test.cases)
    test_p = tuple(model.predict_proba(f) for f in test_features)
    test_decisions = _decisions(
        test_features, test_p, cosine_cutoff=cosine_cutoff,
        logistic_cutoff=logistic_cutoff, selective_margin=margin,
    )
    names = ("majority", "same_surface", "window_cosine",
             "logistic", "logistic_selective")
    def case_trace(cases, decisions, probabilities):
        return [
            {
                "case_id": item.case_id, "gold_same": item.gold_same,
                "probability": prob,
                "decisions": dict(zip(names, choice)),
            }
            for item, choice, prob in zip(cases, decisions, probabilities)
        ]
    grouped_ids = {
        "full_test": {item.case_id for item in test.cases},
        "clean_test": set(audit.clean_test_case_ids),
        "clean_router_test": set(audit.router_eligible_clean_test_case_ids),
    }
    views = {}
    for view, allowed in grouped_ids.items():
        subset = [(item, decisions) for item, decisions in
                  zip(test.cases, test_decisions) if item.case_id in allowed]
        view_cases = [item for item, _ in subset]
        view_decisions = [decisions for _, decisions in subset]
        views[view] = {
            name: _metrics(view_cases, [item[i] for item in view_decisions])
            for i, name in enumerate(names)
        }
    dev_results = {
        name: _metrics(dev.cases, [item[i] for item in dev_decisions])
        for i, name in enumerate(names)
    }
    return {
        "experiment": "WSD006_real_swedish_WiC_fixed_baselines",
        "protocol": "experiments/swewic_prediction/PROTOCOL_WSD006.md",
        "source_zip_sha256": source_receipt["zip_sha256"],
        "source_members_sha256": source_receipt["member_sha256"],
        "cpu_affinity": list(cores),
        "python": platform.python_version(),
        "fit": fit_record,
        "dev_metrics": dev_results,
        "test_views": views,
        "test_trace": case_trace(test.cases, test_decisions, test_p),
        "dev_trace": case_trace(dev.cases, dev_decisions, dev_p),
        "limitations": [
            "train examples Wiktionary-derived, dev/test SALDO-linked",
            "source surfaces and lemmas may overlap across splits",
            "unrestricted full test includes one exact dev/test duplicate",
            "binary WiC label is not an individual sense ID",
            "no real Swedish language model or supervised word sense inventory",
        ],
    }


if __name__ == "__main__":
    print("WSD006_JSON=" + json.dumps(evaluate(), sort_keys=True, allow_nan=False))
