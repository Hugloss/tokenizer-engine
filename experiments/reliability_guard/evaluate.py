"""Frozen WSD004 independent ordinary and shifted pseudo-evidence replay.

Training uses train ONLY; WSD002 gate cutoff uses validation ONLY; neither
WSD004 rule nor model is tuned on test/shift. No real Swedish corpus used.
"""

from collections import Counter
import json
import os

from experiments.learned_sense_gate.fixture import SENSES, cases
from tokenizer_engine.learned_gate import (
    LabeledSignals, fit_family_model, tune_validation,
)
from tokenizer_engine.reliability_guard import (
    ReliabilityPolicy, guard_selection, prepare_family_evidence,
)


def pin_two_cores():
    if not hasattr(os, "sched_getaffinity") or not hasattr(os, "sched_setaffinity"):
        raise RuntimeError("two-CPU affinity unavailable")
    cores = tuple(sorted(os.sched_getaffinity(0))[:2])
    if len(cores) != 2:
        raise RuntimeError("fewer than two available CPUs")
    os.sched_setaffinity(0, set(cores))
    if len(os.sched_getaffinity(0)) != 2:
        raise RuntimeError("cannot pin two CPU cores")
    return cores


def rows(split):
    return tuple(LabeledSignals(c.case_id, c.split, c.gold, c.signals)
                 for c in cases(split))


def one_cohort(model, gate, policy, split):
    observations = []
    baseline_selected = baseline_unsafe = guarded_selected = guarded_unsafe = 0
    reasons = Counter()
    for example in rows(split):
        selection = model.select(example.signals, gate)
        snapshot = prepare_family_evidence(model, example.signals)
        audit = guard_selection(selection, snapshot, policy)
        accepted = audit.accepted
        if accepted and selection.choice is None:
            raise AssertionError("guard fabricated a selection")
        unsafe = example.gold is None or example.gold != selection.choice
        if selection.choice is not None:
            baseline_selected += 1
            baseline_unsafe += int(unsafe)
        if accepted:
            guarded_selected += 1
            guarded_unsafe += int(unsafe)
        reasons[audit.reason] += 1
        observations.append({
            "case_id": example.case_id, "gold": example.gold,
            "baseline_choice": selection.choice,
            "guarded_choice": selection.choice if accepted else None,
            "confidence": selection.prediction.confidence,
            "reason": audit.reason,
            "supporting": list(audit.supporting), "opposing": list(audit.opposing),
            "conflicting": list(audit.conflicting), "unknown": list(audit.unknown),
            "signal_sha256": snapshot.signal_sha256,
        })
    total = len(observations)
    assert total == 150
    return {
        "split": split, "count": total,
        "baseline_selected": baseline_selected,
        "baseline_unsafe": baseline_unsafe,
        "baseline_coverage": baseline_selected / total,
        "baseline_selected_error_rate":
            baseline_unsafe / baseline_selected if baseline_selected else None,
        "guarded_selected": guarded_selected,
        "guarded_unsafe": guarded_unsafe,
        "guarded_coverage": guarded_selected / total,
        "guarded_selected_error_rate":
            guarded_unsafe / guarded_selected if guarded_selected else None,
        "reasons": dict(sorted(reasons.items())),
        "observations": observations,
    }


def evaluate():
    cores = pin_two_cores()
    training = rows("train")
    validation = rows("validation")
    model = fit_family_model(training, SENSES)
    gate = tune_validation(model, validation)
    policy = ReliabilityPolicy()  # exactly the preregistered WSD004 default
    heldout = [one_cohort(model, gate, policy, split)
               for split in ("test", "shift")]
    return {
        "protocol": "experiments/reliability_guard/PROTOCOL_WSD004.md",
        "cpu_affinity": list(cores),
        "model_training_sha256": model.training_sha256,
        "train_count": len(training),
        "validation_count": len(validation),
        "model_senses": list(model.senses),
        "family_weights": dict(zip(model.families, model.weights)),
        "original_gate": {
            "threshold": gate.threshold, "min_families": gate.min_families,
            "abstain_all": gate.abstain_all,
            "validation_selected": gate.validation_selected,
            "validation_unsafe": gate.validation_unsafe,
        },
        "reliability_policy": {
            "min_supporting": policy.min_supporting,
            "max_opposing": policy.max_opposing,
            "min_strength": policy.min_strength,
            "min_margin": policy.min_margin,
            "reject_unknown": policy.reject_unknown,
            "reject_conflicts": policy.reject_conflicts,
            "positive_weight_only": policy.positive_weight_only,
        },
        "heldout": heldout,
    }


if __name__ == "__main__":
    print("WSD004_JSON=" + json.dumps(evaluate(), sort_keys=True))
