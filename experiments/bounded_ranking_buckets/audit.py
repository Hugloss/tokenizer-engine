"""Independent source-pinned audit of both frozen EXP027 lexical DP receipts.

No runtime speedup claims are reconstructed from medians alone. Audits ALL
raw timing pairs, exact original Git objects, original authored fixture,
scope of opt-in, complete parity case counts and the failed default guard.
"""

import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

from benchmark import BASELINE, FIXTURE_SHA256, SOURCE, _historical_fixture, fixture_identity


SOURCES = {
    "default_candidate": (
        "f54bfb9beab91c63a6864ad5f3dc338761192421", SOURCE
    ),
    "opt_in": (
        "fccfa268414086ea590a3f6cdbc8ea8b1c5b3bd4",
        "src/tokenizer_engine/bounded_compounds.py",
    ),
}
NAMES = ("sparse_decide", "dense_decide", "unicode_analyze",
         "unknown_decide", "cold_construct")


def _git_bytes(commit, path):
    if (type(commit) is not str
            or re.fullmatch(r"[a-f0-9]{40}", commit) is None):
        raise ValueError("Invalid commit identity")
    return subprocess.check_output(["git", "show", f"{commit}:{path}"])


def audit_object(receipt):
    if type(receipt) is not dict:
        raise ValueError("receipt is not a JSON object")
    variant = receipt.get("variant", "default_candidate")
    if type(variant) is not str or variant not in SOURCES:
        raise ValueError("Unrecognized original experiment variant")
    commit, source_path = SOURCES[variant]
    if (receipt.get("study") != "EXP027"
            or receipt.get("baseline_commit") != BASELINE
            or receipt.get("candidate_commit") != commit
            or receipt.get("rounds") != 9
            or receipt.get("hash_seed") != "0"
            or type(receipt.get("python")) is not str
            or not receipt["python"].startswith("3.11.")):
        raise ValueError("Protocol or source experiment identity does not match")
    cores = receipt.get("affinity_cores")
    if (type(cores) is not list or len(cores) != 2 or cores[0] >= cores[1]
            or any(type(x) is not int or x < 0 for x in cores)):
        raise ValueError("Exactly two increasing CPU affinity cores are required")
    base_source = _git_bytes(BASELINE, SOURCE)
    if receipt.get("baseline_sha256") != hashlib.sha256(base_source).hexdigest():
        raise ValueError("Original baseline source hash mismatch")
    candidate_source = _git_bytes(commit, source_path)
    if receipt.get("candidate_sha256") != hashlib.sha256(candidate_source).hexdigest():
        raise ValueError("Candidate source hash mismatch")
    if variant == "opt_in":
        if (receipt.get("original_default_unchanged") is not True
                or receipt.get("candidate_source_path") != source_path):
            raise ValueError("Opt-in variant's default-source identity missing")
        if _git_bytes(commit, SOURCE) != base_source:
            raise ValueError("Default-source changed in opt-in experimental run")
    else:
        if receipt.get("original_default_unchanged") is True:
            raise ValueError("First default-overwrite run falsely claims unchanged source")
    grid = _historical_fixture().scenarios()
    if (receipt.get("fixture_sha256") != FIXTURE_SHA256
            or receipt["fixture_sha256"] != fixture_identity(grid)):
        raise ValueError("Frozen authored fixture has changed")
    rows = receipt.get("scenarios")
    if type(rows) is not list or len(rows) != len(grid):
        raise ValueError("Expected five complete authored workloads")
    parity, metrics = 0, {}
    for row, (name, vocab, words, operation, top_k, max_parts) in zip(rows, grid):
        if type(row) is not dict or row.get("name") != name or name not in NAMES:
            raise ValueError("Scenario duplicate, missing, or out of order")
        expected = {
            "operation": operation, "top_k": top_k,
            "words": len(words), "unique_words": len(set(words)),
            "lexemes": len(vocab), "max_parts": max_parts,
            "repetitions": 4 if name in ("dense_decide", "cold_construct") else 10,
            "exact_parity_cases": len(set(words)) * 8,
        }
        if any(row.get(k) != v or type(row.get(k)) is not type(v)
               for k, v in expected.items()):
            raise ValueError(f"{name}: mismatched cohort or full-output parity")
        pairs = row.get("timing_pairs_ns")
        if type(pairs) is not list or len(pairs) != 9:
            raise ValueError(f"{name}: expected nine paired timing rounds")
        for pair in pairs:
            if (type(pair) is not dict
                    or set(pair) != {"baseline_ns", "candidate_ns"}
                    or any(type(v) is not int or v <= 0 for v in pair.values())):
                raise ValueError(f"{name}: original raw time pair invalid")
        old_median = statistics.median(x["baseline_ns"] for x in pairs)
        new_median = statistics.median(x["candidate_ns"] for x in pairs)
        speedup = old_median / new_median
        if (row.get("baseline_median_ns") != old_median
                or row.get("candidate_median_ns") != new_median
                or type(row.get("speedup")) is not float
                or not math.isclose(row["speedup"], speedup,
                                    rel_tol=1e-14, abs_tol=0.0)):
            raise ValueError(f"{name}: summary not derived from original raw timings")
        metrics[name] = speedup
        parity += row["exact_parity_cases"]
    if parity != 1096:
        raise ValueError("Incomplete full-output parity accounting")
    safe_default = (
        metrics["dense_decide"] > 1.05
        and metrics["sparse_decide"] >= (1 / 1.03)
        and metrics["unknown_decide"] >= (1 / 1.03)
    )
    if safe_default:
        raise ValueError("Archived first study unexpectedly passes default guard")
    return {
        "variant": variant,
        "candidate_commit": commit,
        "complete_exact_output_comparisons": parity,
        "timing_pairs": 45,
        "raw_timings": 90,
        "dense_speedup": metrics["dense_decide"],
        "default_adoption_guard_passed": False,
    }


def audit(path):
    return audit_object(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    directory = Path(__file__).resolve().parent
    for name in ("receipt_027_default_candidate.json", "receipt_027_opt_in.json"):
        result = audit(directory / name)
        print(name, json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
