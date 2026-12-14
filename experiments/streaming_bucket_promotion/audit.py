"""EXP030 independent audit of both exact-source 3-arm component receipts.

No historical timing is repeated. Read pinned original Git blobs and verify
all raw observations, cohorts, source hashes and frozen numerical guards.
"""

import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

from benchmark import BASELINE, HISTORIC_SHA, SOURCES, fixture_hashes, scenarios

FROZEN_RUNS = {
    "5039078fa276b50e896c086bffce9dc3e29ca03c": {
        "variant": "initial8",
        "promotions": {"min_bucket_size": 8, "min_top_k": 8},
        "scenario_count": 7,
    },
    "a3dc2d588d31db491324f583ff6d748e551cb989": {
        "variant": "promotion4",
        "promotions": {"min_bucket_size": 4, "min_top_k": 4},
        "scenario_count": 8,
    },
}
ARM_KEYS = ("original", "bounded", "streaming")
HISTORICAL_NAMES = (
    "sparse_decide", "dense_decide", "unicode_analyze",
    "unknown_decide", "cold_construct", "medium_overlap_decide",
    "shallow_sparse_analyze", "holdout_overlap_decide",
)


def pinned_blob(sha, path):
    if type(sha) is not str or re.fullmatch(r"[a-f0-9]{40}", sha) is None:
        raise ValueError("Unpinned original Git source identity")
    return subprocess.check_output(["git", "show", f"{sha}:{path}"])


def inspect(receipt):
    if type(receipt) is not dict:
        raise ValueError("Receipt must be a complete mapping")
    sha = receipt.get("candidate_commit")
    if sha not in FROZEN_RUNS:
        raise ValueError("Unknown frozen candidate commit")
    protocol = FROZEN_RUNS[sha]
    variant = receipt.get("variant", "initial8")
    if (variant != protocol["variant"]
            or receipt.get("study") != "EXP030"
            or receipt.get("baseline_commit") != BASELINE
            or receipt.get("hash_seed") != "0"
            or receipt.get("rounds") != 9):
        raise ValueError("Experiment candidate identity or round budget changed")
    if receipt.get("promotion") != protocol["promotions"]:
        raise ValueError("Promotion threshold differs from frozen source protocol")
    if (type(receipt.get("python")) is not str
            or not receipt["python"].startswith("3.11.")):
        raise ValueError("Python experiment identity mismatch")
    cores = receipt.get("affinity_cores")
    if (type(cores) is not list or len(cores) != 2 or cores[0] >= cores[1]
            or any(type(c) is not int or c < 0 for c in cores)):
        raise ValueError("Exactly two increasing CPU affinity cores required")
    sources = receipt.get("source_sha256")
    if type(sources) is not dict or set(sources) != set(ARM_KEYS):
        raise ValueError("Missing complete source checksums")
    for arm, path in SOURCES.items():
        pinned = BASELINE if arm != "streaming" else sha
        expected = pinned_blob(pinned, path)
        if sources.get(arm) != hashlib.sha256(expected).hexdigest():
            raise ValueError(f"{arm}: source blob checksum differs")
        if arm != "streaming" and pinned_blob(sha, path) != expected:
            raise ValueError(f"{arm}: original source modified")
    _, full_grid = scenarios()
    grid = full_grid[:protocol["scenario_count"]]
    all_hashes = fixture_hashes(full_grid)
    expected_hashes = {
        "historic": HISTORIC_SHA,
        "additional": all_hashes["additional"],
    }
    if protocol["scenario_count"] == 8:
        expected_hashes["independent_holdout"] = all_hashes["independent_holdout"]
    if receipt.get("fixture_sha256") != expected_hashes:
        raise ValueError("Original or authored holdout fixture digest differs")
    rows = receipt.get("scenarios")
    if type(rows) is not list or len(rows) != len(grid):
        raise ValueError("Incomplete frozen original input grid")
    parity, metrics = 0, {}
    for row, (name, vocab, words, operation, top_k, max_parts) in zip(rows, grid):
        if type(row) is not dict or row.get("name") != name or name not in HISTORICAL_NAMES:
            raise ValueError("Scenario order, name or duplicate invalid")
        expected = {
            "operation": operation, "top_k": top_k,
            "words": len(words), "unique_words": len(set(words)),
            "lexemes": len(vocab), "max_parts": max_parts,
            "repetitions": 4 if name in ("dense_decide", "cold_construct")
                else 3 if name in ("medium_overlap_decide", "holdout_overlap_decide")
                else 10,
            "full_baseline_bounded_parity": len(set(words))*8,
            "full_baseline_streaming_parity": len(set(words))*8,
        }
        if any(type(row.get(key)) is not type(value) or row.get(key) != value
               for key, value in expected.items()):
            raise ValueError(f"{name}: fixture cohort or public parity changed")
        times = row.get("timing_triplets_ns")
        if type(times) is not list or len(times) != 9:
            raise ValueError(f"{name}: incomplete nine original triplets")
        for triple in times:
            if (type(triple) is not dict
                    or set(triple) != {key+"_ns" for key in ARM_KEYS}
                    or any(type(x) is not int or x <= 0 for x in triple.values())):
                raise ValueError(f"{name}: malformed original timing sample")
        medians = {}
        for arm in ARM_KEYS:
            median = statistics.median(x[arm+"_ns"] for x in times)
            if row.get(arm+"_median_ns") != median:
                raise ValueError(f"{name}: original median disagrees with raw times")
            medians[arm] = median
        original_ratio = medians["original"] / medians["streaming"]
        bounded_ratio = medians["bounded"] / medians["streaming"]
        if (type(row.get("speedup_vs_original")) is not float
                or type(row.get("streaming_vs_bounded")) is not float
                or not math.isclose(original_ratio,row["speedup_vs_original"],rel_tol=1e-14)
                or not math.isclose(bounded_ratio,row["streaming_vs_bounded"],rel_tol=1e-14)):
            raise ValueError(f"{name}: speedup not derived from original times")
        metrics[name]=(original_ratio,bounded_ratio)
        parity += row["full_baseline_bounded_parity"]+row["full_baseline_streaming_parity"]
    guards = {
        "dense_speedup_vs_original": metrics["dense_decide"][0],
        "dense_fraction_of_bounded_speed": metrics["dense_decide"][1],
        "sparse_vs_original": metrics["sparse_decide"][0],
        "unicode_vs_original": metrics["unicode_analyze"][0],
        "unknown_vs_original": metrics["unknown_decide"][0],
        "shallow_vs_original": metrics["shallow_sparse_analyze"][0],
        "cold_vs_original": metrics["cold_construct"][0],
        "medium_vs_original": metrics["medium_overlap_decide"][0],
    }
    if protocol["scenario_count"] == 8:
        guards["holdout_vs_original"]=metrics["holdout_overlap_decide"][0]
    observed=receipt.get("guard_metrics")
    if type(observed) is not dict or set(observed) != set(guards):
        raise ValueError("Missing or fabricated guard metrics")
    for key,value in guards.items():
        if type(observed[key]) is not float or not math.isclose(
                observed[key],value,rel_tol=1e-14):
            raise ValueError(f"Incorrect frozen guard metric {key}")
    min_keys=("sparse_vs_original","unicode_vs_original","unknown_vs_original",
              "shallow_vs_original","cold_vs_original")
    if protocol["scenario_count"] == 8:
        min_keys += ("holdout_vs_original",)
    passes=(
        guards["dense_speedup_vs_original"]>=1.05
        and guards["dense_fraction_of_bounded_speed"]>=0.90
        and all(guards[key]>=0.97 for key in min_keys)
    )
    if receipt.get("met_preregistered_mixed_guard") is not passes:
        raise ValueError("Frozen experiment guard misreported")
    if protocol["scenario_count"] == 7 and passes:
        raise ValueError("Historical failed original trial misclassified")
    return {
        "candidate_commit":sha,
        "variant":protocol["variant"],
        "scenarios":len(rows),
        "raw_timing_samples":len(rows)*9*3,
        "complete_public_parity_checks":parity,
        "dense_speedup_vs_original":guards["dense_speedup_vs_original"],
        "dense_fraction_of_bounded_speed":guards["dense_fraction_of_bounded_speed"],
        "met_preregistered_mixed_guard":passes,
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    directory = Path(__file__).resolve().parent
    for filename in ("receipt_030_initial.json", "receipt_030_early_promotion.json"):
        print(filename, json.dumps(audit(directory / filename), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
