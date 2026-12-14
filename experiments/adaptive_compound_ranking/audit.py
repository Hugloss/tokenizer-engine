"""EXP028 original-source, original-timing independent evidence auditor.

Reads pinned Git blobs for each candidate implementation; verifies every
frozen source identity, fixture cohort, all original paired triple-arm times,
medians, parity accounting and the unpassed deployment guard. Does not
retime or fabricate missing observations.
"""

import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

from benchmark import BASELINE, FROZEN_FIXTURE, SOURCES, frozen_fixture


CANDIDATE_COMMITS = (
    "88d2bff26f76ccd04d91307552aac16d7f0b61d9",  # initial
    "4dccf2cd913d458b7249f52081a7e61b6b83599b",  # unplanned repeat
    "4acaf91f05d76ae211198551139ffe86364fab0a",  # amended
)
NAMES = ("sparse_decide", "dense_decide", "unicode_analyze",
         "unknown_decide", "cold_construct")
MINIMUM_COMPARISONS = 1096
ADMISSION = {
    "min_k": 4, "min_parts": 3, "min_edges": 24,
    "relative_edges_per_codepoint": 2,
}
ARM_KEYS = ("original", "bounded", "adaptive")


def pinned_blob(sha, path):
    if type(sha) is not str or re.fullmatch(r"[a-f0-9]{40}", sha) is None:
        raise ValueError("Unpinned Git source SHA")
    return subprocess.check_output(["git", "show", f"{sha}:{path}"])


def inspect(receipt):
    if type(receipt) is not dict:
        raise ValueError("Expected complete JSON receipt object")
    if (receipt.get("study") != "EXP028"
            or receipt.get("protocol") != "experiments/adaptive_compound_ranking/PROTOCOL_028.md"
            or receipt.get("baseline_commit") != BASELINE
            or receipt.get("candidate_commit") not in CANDIDATE_COMMITS
            or receipt.get("hash_seed") != "0"
            or receipt.get("rounds") != 9):
        raise ValueError("Study source identity, seed or rounds mismatch")
    if (type(receipt.get("python")) is not str
            or not receipt["python"].startswith("3.11.")):
        raise ValueError("Python experiment identity mismatch")
    cores = receipt.get("affinity_cores")
    if (type(cores) is not list or len(cores) != 2 or cores[0] >= cores[1]
            or any(type(c) is not int or c < 0 for c in cores)):
        raise ValueError("Exactly two increasing CPU affinity cores required")
    if receipt.get("admission") != ADMISSION:
        raise ValueError("Frozen adaptive admission threshold was changed")
    hashes = receipt.get("source_sha256")
    if type(hashes) is not dict or set(hashes) != set(ARM_KEYS):
        raise ValueError("Incomplete original/source hash registry")
    for arm, path in SOURCES.items():
        source_commit = receipt["candidate_commit"] if arm == "adaptive" else BASELINE
        source_bytes = pinned_blob(source_commit, path)
        if hashes.get(arm) != hashlib.sha256(source_bytes).hexdigest():
            raise ValueError(f"{arm}: source blob checksum differs")
        if arm != "adaptive" and pinned_blob(receipt["candidate_commit"], path) != source_bytes:
            raise ValueError(f"{arm}: original benchmark implementation changed")
    _, grid = frozen_fixture()
    if receipt.get("fixture_sha256") != FROZEN_FIXTURE:
        raise ValueError("Frozen source fixture SHA mismatch")
    rows = receipt.get("scenarios")
    if type(rows) is not list or len(rows) != len(grid):
        raise ValueError("Missing or repeated scenario")
    full_parity = 0
    metrics = {}
    for row, (name, vocab, words, operation, top_k, max_parts) in zip(rows, grid):
        if type(row) is not dict or row.get("name") != name or name not in NAMES:
            raise ValueError("Scenario order or identity changed")
        expected = {
            "operation": operation, "top_k": top_k,
            "words": len(words), "unique_words": len(set(words)),
            "lexemes": len(vocab), "max_parts": max_parts,
            "repetitions": 4 if name in ("dense_decide", "cold_construct") else 10,
            "full_baseline_bounded_parity": len(set(words))*8,
            "full_baseline_adaptive_parity": len(set(words))*8,
        }
        if any(type(row.get(key)) is not type(value) or row.get(key) != value
               for key, value in expected.items()):
            raise ValueError(f"{name}: fixture cohort or exact-parity accounting changed")
        triplets = row.get("timing_triplets_ns")
        if type(triplets) is not list or len(triplets) != 9:
            raise ValueError(f"{name}: requires all nine original timing triplets")
        for triple in triplets:
            if (type(triple) is not dict
                    or set(triple) != {key+"_ns" for key in ARM_KEYS}
                    or any(type(v) is not int or v <= 0 for v in triple.values())):
                raise ValueError(f"{name}: malformed original timing triples")
        medians = {}
        for arm in ARM_KEYS:
            median = statistics.median(x[arm+"_ns"] for x in triplets)
            if row.get(arm+"_median_ns") != median:
                raise ValueError(f"{name}: unverified original median {arm}")
            medians[arm] = median
        speedup = medians["original"] / medians["adaptive"]
        bounded_relative = medians["bounded"] / medians["adaptive"]
        if (type(row.get("speedup_vs_original")) is not float
                or type(row.get("adaptive_vs_bounded")) is not float
                or not math.isclose(row["speedup_vs_original"], speedup, rel_tol=1e-14)
                or not math.isclose(row["adaptive_vs_bounded"], bounded_relative, rel_tol=1e-14)):
            raise ValueError(f"{name}: reported speedup not supported by original times")
        metrics[name] = (speedup, bounded_relative)
        full_parity += row["full_baseline_bounded_parity"] + row["full_baseline_adaptive_parity"]
    if full_parity != MINIMUM_COMPARISONS*2:
        raise ValueError("Missing complete output identity evidence")
    guards = {
        "dense_speedup_vs_original": metrics["dense_decide"][0],
        "dense_fraction_of_bounded_speed": metrics["dense_decide"][1],
        "sparse_vs_original": metrics["sparse_decide"][0],
        "unicode_vs_original": metrics["unicode_analyze"][0],
        "unknown_vs_original": metrics["unknown_decide"][0],
        "cold_vs_original": metrics["cold_construct"][0],
    }
    recorded = receipt.get("guard_metrics")
    if type(recorded) is not dict or set(recorded) != set(guards):
        raise ValueError("Missing complete frozen guard metrics")
    for key, observed in guards.items():
        if (type(recorded[key]) is not float
                or not math.isclose(observed, recorded[key], rel_tol=1e-14)):
            raise ValueError(f"Guard metric {key} disagrees with original times")
    accepted = (
        guards["dense_speedup_vs_original"] >= 1.05
        and guards["dense_fraction_of_bounded_speed"] >= 0.90
        and all(guards[k] >= 0.97 for k in (
            "sparse_vs_original", "unicode_vs_original",
            "unknown_vs_original", "cold_vs_original"
        ))
    )
    if receipt.get("met_preregistered_mixed_guard") is not accepted:
        raise ValueError("Frozen mixed-workload guard was misreported")
    if accepted:
        raise ValueError("Unexpected promotion: archived negative run passes guard")
    return {
        "candidate_commit": receipt["candidate_commit"],
        "scenarios": len(rows),
        "raw_timing_samples": 5*9*3,
        "triplets": 5*9,
        "complete_public_parity_checks": full_parity,
        "dense_speedup_vs_original": guards["dense_speedup_vs_original"],
        "met_preregistered_mixed_guard": accepted,
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    directory = Path(__file__).resolve().parent
    for filename in (
        "receipt_028_initial.json",
        "receipt_028_unplanned_replication.json",
        "receipt_028_empty_fastpath.json",
    ):
        result = audit(directory / filename)
        print(filename, json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
