"""EXP031 independent exact-original-source and complete timing receipt audit.

Validate original Git identities, authored cohort digests, each timed
nanosecond triplet, original callback accounting and all supported public
snapshot equality checks. Never infer model-quality claims from this data.
"""

import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

from benchmark import BASELINE, FROZEN_FIXTURE, SOURCES, cohort_sha, workloads


EXPECTED_CANDIDATE = "80f6fa0bbc5d918367ca2ffabaf69417a494cefd"
ARM_KEYS = ("two_pass", "one_pass", "snapshot_only")
NAMES = ("sparse_compound", "dense_compound",
         "unicode_compound", "unknown_compound")
PINNED_ORIGINALS = frozenset({
    "original_compounds", "streaming_compounds",
    "snapshot", "adaptive_compounds",
})


def pinned_file(commit, path):
    if type(commit) is not str or re.fullmatch(r"[a-f0-9]{40}", commit) is None:
        raise ValueError("Invalid source commit identifier")
    return subprocess.check_output(["git", "show", f"{commit}:{path}"])


def inspect(receipt, *, expected_commit=EXPECTED_CANDIDATE):
    if type(receipt) is not dict:
        raise ValueError("Expected complete original JSON object")
    if (receipt.get("study") != "EXP031"
            or receipt.get("baseline_commit") != BASELINE
            or receipt.get("candidate_commit") != expected_commit
            or receipt.get("hash_seed") != "0"
            or receipt.get("rounds") != 9):
        raise ValueError("Original experiment source identity, seed or rounds mismatch")
    if (type(receipt.get("python")) is not str
            or not receipt["python"].startswith("3.11.")):
        raise ValueError("Wrong pinned Python environment")
    cores = receipt.get("affinity_cores")
    if (type(cores) is not list or len(cores) != 2 or cores[0] >= cores[1]
            or any(type(c) is not int or c < 0 for c in cores)):
        raise ValueError("Exactly two increasing CPU affinity cores required")
    hashes = receipt.get("source_sha256")
    if type(hashes) is not dict or set(hashes) != set(SOURCES):
        raise ValueError("Incomplete original/source sha256 pins")
    for key,path in SOURCES.items():
        candidate = pinned_file(expected_commit, path)
        if hashes[key] != hashlib.sha256(candidate).hexdigest():
            raise ValueError(f"{key}: candidate source SHA mismatch")
        if key in PINNED_ORIGINALS:
            original = pinned_file(BASELINE, path)
            if candidate != original:
                raise ValueError(f"{key}: default/prior analyzer source mutated")
    grid = workloads()
    if (receipt.get("historical_fixture_sha256") != FROZEN_FIXTURE
            or receipt.get("selected_cohort_sha256") != cohort_sha(grid)):
        raise ValueError("Author-frozen fixture or selected cohort identity changed")
    rows = receipt.get("scenarios")
    if type(rows) is not list or len(rows) != len(grid):
        raise ValueError("Original scenario count changed")
    total_callback_savings = 0
    exact_cases = 0
    for row,(name,vocab,words,max_parts,repetitions) in zip(rows,grid):
        if type(row) is not dict or row.get("name") != name or name not in NAMES:
            raise ValueError("Scenario duplicate, order or identity changed")
        expected = {
            "words":len(words),"unique_words":len(set(words)),
            "lexemes":len(vocab),"max_parts":max_parts,"repetitions":repetitions,
        }
        if any(type(row.get(key)) is not type(value) or row.get(key) != value
               for key,value in expected.items()):
            raise ValueError(f"{name}: source cohort or comparison workload changed")
        checks = row.get("checks")
        if type(checks) is not dict or set(checks) != {
            "full_decision_and_slice_equalities","unique_words","source_callback_counts"
        }:
            raise ValueError(f"{name}: incomplete public/callback checks")
        if (checks["unique_words"] != len(set(words))
                or checks["full_decision_and_slice_equalities"] != len(set(words))*8):
            raise ValueError(f"{name}: complete snapshot parity accounting changed")
        calls = checks.get("source_callback_counts")
        if type(calls) is not dict or set(calls) != set(ARM_KEYS):
            raise ValueError(f"{name}: original source callback evidence missing")
        source_positions = sum(len(word) for word in sorted(set(words)))
        if (calls.get("one_pass") != source_positions
                or calls.get("snapshot_only") != source_positions
                or calls.get("two_pass") != 2*source_positions):
            raise ValueError(f"{name}: original physical source scan counts changed")
        total_callback_savings += source_positions
        exact_cases += checks["full_decision_and_slice_equalities"]
        samples = row.get("timing_triplets_ns")
        if type(samples) is not list or len(samples) != 9:
            raise ValueError(f"{name}: expected all nine original timing triplets")
        for t in samples:
            if (type(t) is not dict or set(t) != {key+"_ns" for key in ARM_KEYS}
                    or any(type(v) is not int or v <= 0 for v in t.values())):
                raise ValueError(f"{name}: malformed original timestamp")
        medians={}
        for key in ARM_KEYS:
            median=statistics.median(t[key+"_ns"] for t in samples)
            if row.get(key+"_median_ns") != median:
                raise ValueError(f"{name}: reported median disagrees with all raw timings")
            medians[key]=median
        same = medians["two_pass"]/medians["one_pass"]
        less = medians["snapshot_only"]/medians["one_pass"]
        if (type(row.get("source_reuse_speedup")) is not float
                or type(row.get("one_pass_vs_snapshot_only")) is not float
                or not math.isclose(same,row["source_reuse_speedup"],rel_tol=1e-14)
                or not math.isclose(less,row["one_pass_vs_snapshot_only"],rel_tol=1e-14)):
            raise ValueError(f"{name}: summary not derived from original timing pairs")
    expected_total={
        "all_exact_cases": exact_cases,
        "all_saved_callbacks":total_callback_savings,
        "all_original_timing_samples":len(grid)*9*3,
        "passes_frozen_reuse_guard":all(
            row["source_reuse_speedup"]>=1.05 for row in rows
        ),
    }
    for key,value in expected_total.items():
        if receipt.get(key) is not value and (
                type(receipt.get(key)) is not type(value)
                or receipt.get(key) != value):
            raise ValueError(f"{key}: total original evidence disagrees")
    if expected_total["all_exact_cases"] != 440:
        raise ValueError("Missing complete public output equality evidence")
    return {
        "candidate_commit": expected_commit,
        "cohorts":len(rows),
        "paired_three_arm_rounds":len(rows)*9,
        "raw_timing_samples":len(rows)*9*3,
        "complete_public_equalities":exact_cases,
        "saved_source_position_callbacks":total_callback_savings,
        "met_preregistered_speedup_guard":
            expected_total["passes_frozen_reuse_guard"],
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    directory = Path(__file__).resolve().parent
    print(json.dumps(audit(directory / "receipt_031.json"),
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
