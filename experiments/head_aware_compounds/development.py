"""Reproduce the exact previous development cohort; score only development.

Private authorized inputs are supplied outside the repository. The earlier
heldouts are reconstructed for exclusion only, never passed to any analyzer.
Run at the repo root, on two CPU cores, after freezing this producer in Git.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

from experiments.compound_qualification_replay_20261230 import _historical_context
from experiments.compoundpiece_qualification import build, read_reference, score, select_cohorts
from experiments.morphology_development import TaskQuery
from experiments.morphology_eval import evaluate
from experiments.morphology_exposure_audit import _words
from experiments.morphology_fixture_exposure import fixture_exposure
from experiments.morphology_partition import _digest
from experiments.head_aware_compounds.policy import ARMS, candidate

PREVIOUS = Path("experiments/compound_qualification_20261230")


def run(root, producer):
    if len(os.sched_getaffinity(0)) != 2 or not __debug__:
        raise ValueError("two CPU cores and enabled assertions required")
    state = _historical_context(root)
    cp = state["root"] / "compoundpiece"
    pin = lambda p: sha256(p.read_bytes()).hexdigest()
    prior = json.loads((PREVIOUS / "compoundpiece_freeze.json").read_text())
    assert pin(PREVIOUS / "compoundpiece_freeze.json") == "480ab06ffca3e9c524b046e01bb3d8768c99cc168318821e6f578c6d1a16e99d"
    assert state["audit"].report() == prior["prior_exposure"]
    pins = {p: tuple(v) for p, v in json.loads((cp / "current-pins.json").read_text()).items()}
    audit = fixture_exposure(files={p: Path(p).read_bytes() for p in pins}, pins=pins,
        commit="2cb115506f06ede57785f97c526d0b9e68857102", prior_words=tuple(sorted(state["audit"].words)))
    assert audit.report() == prior["merged_diff_exposure"]
    exposure = set(audit.words)
    for p in ("experiments/compoundpiece_qualification.py", "tests/test_compoundpiece_qualification.py"):
        exposure |= _words(Path(p).read_text())
    references = {}
    for name in ("train.csv", "valid.csv"):
        receipt = cp / (name + ".189.receipt.json")
        assert pin(receipt) == prior["original_receipts_sha256"][name]
        references[name], counts = read_reference((cp / name).read_bytes(), receipt.read_bytes(),
                                                receipt_sha256=pin(receipt), filename=name)
        assert counts == prior["source_counts"][name.split(".")[0]]
    cohorts = select_cohorts(references["train.csv"], references["valid.csv"],
                             exposure=exposure, primary=state["part"])
    assert cohorts.report == prior["cohorts"]
    cases = state["proposal"].proposed_cases(state["narrow"], arm="development", kind="derivation")
    assert len(cases) == 1245
    development = cohorts.development
    del cohorts, references
    # From here onward, only development references reach analyzers.
    entries = state["citation"].entries
    plain, _, _ = build(entries, "baseline")
    historical = json.loads((PREVIOUS / "guarded_development.json").read_text())
    reports = {}
    for name in ARMS:
        policy, morph = candidate(entries, name)
        cr = score(development, plain, policy, morph)
        c8 = evaluate(cases, (), analyzer=TaskQuery(morph, "derivation"), baseline=plain, candidate=policy)
        reports[name] = {"compound": cr, "c8": c8["derivation"], "derivation_splits": c8["derivation_splits"]}
        if name == "guarded_conservative":
            assert reports[name] == historical["reports"][name]
        print("DEVELOPMENT", name, json.dumps(reports[name], sort_keys=True), flush=True)
    eligible = [n for n, r in reports.items()
                if r["compound"]["candidate_positive_exact"] >= 381
                and r["compound"]["candidate_negative_recognized_split"] <= 29
                and r["derivation_splits"]["candidate"]["count"] <= 33]
    selected = max(eligible, key=lambda n: (
        reports[n]["compound"]["candidate_positive_exact"],
        -reports[n]["compound"]["candidate_negative_recognized_split"],
        -reports[n]["derivation_splits"]["candidate"]["count"]))
    return {"evidence_class": "development-only-head-aware-compound-v1",
            "producer_commit": producer, "previous_freeze_sha256": pin(PREVIOUS / "compoundpiece_freeze.json"),
            "previous_development_sha256": pin(PREVIOUS / "guarded_development.json"),
            "compound_development": prior["cohorts"]["development"],
            "derivation_development_sha256": _digest([(c.surface, c.kind, c.base, c.features) for c in cases]),
            "derivation_development_count": len(cases), "cpu_cores": 2,
            "arms": {n: list(a) for n, a in ARMS.items()}, "reports": reports,
            "eligible": eligible, "selected": selected, "heldouts_scored": False,
            "editorial_scored": False, "training_performed": False, "production_promoted": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", required=True)
    parser.add_argument("--producer-commit", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise FileExistsError(output)
    result = run(args.private_dir, args.producer_commit)
    with output.open("x") as f:
        json.dump(result, f, sort_keys=True, indent=2)
        f.write("\n")
