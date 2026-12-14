"""Independent structural and source-identity audit of frozen EXP026 receipts.

No inference from median-only reporting. This does not pretend to replay
historical wall-clock timings, but verifies all retained raw observations,
source pins, exact-check cohort counts and computed statistics.
"""

import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

from benchmark import BASELINE, SOURCE, scenarios


EXPECTED = ("sparse_decide", "dense_decide", "unicode_analyze",
            "unknown_decide", "cold_construct")
ORIGINALS = ("a8344966af509c22dec9aad5c35867a4a448ce27",
             "76bdffe61c9a6bd23540722599dd1cc5221feb82")


def _git_file(commit):
    if not isinstance(commit, str) or re.fullmatch(r"[a-f0-9]{40}", commit) is None:
        raise ValueError("commit identity malformed")
    return subprocess.check_output(["git", "show", f"{commit}:{SOURCE}"])


def audit_object(receipt):
    if type(receipt) is not dict:
        raise ValueError("receipt must be a mapping")
    if (receipt.get("study") != "EXP026"
            or receipt.get("baseline_commit") != BASELINE
            or receipt.get("candidate_commit") not in ORIGINALS
            or receipt.get("hash_seed") != "0"
            or receipt.get("rounds") != 9):
        raise ValueError("study identity, hash seed or protocol wrong")
    cores = receipt.get("affinity_cores")
    if (type(cores) is not list or len(cores) != 2
            or any(type(core) is not int or core < 0 for core in cores)
            or cores[0] >= cores[1]):
        raise ValueError("invalid two-core affinity")
    if not isinstance(receipt.get("python"), str) or not receipt["python"].startswith("3.11."):
        raise ValueError("unexpected Python implementation")
    for key, commit in (("baseline_sha256", BASELINE),
                        ("candidate_sha256", receipt["candidate_commit"])):
        actual = hashlib.sha256(_git_file(commit)).hexdigest()
        if receipt.get(key) != actual:
            raise ValueError(f"{key} does not match pinned Git source")
    grid = scenarios()
    fixture = json.dumps([
        [name, vocab, words, method, k, max_parts]
        for name, vocab, words, method, k, max_parts in grid
    ], sort_keys=True, ensure_ascii=False).encode("utf-8")
    if receipt.get("fixture_sha256") != hashlib.sha256(fixture).hexdigest():
        raise ValueError("authored fixture identity mismatch")
    rows = receipt.get("scenarios")
    if type(rows) is not list or len(rows) != len(grid):
        raise ValueError("missing scenario or duplicated scenario")
    parity = 0
    for row, (name, vocab, words, operation, top_k, max_parts) in zip(rows, grid):
        if type(row) is not dict or row.get("name") != name or name not in EXPECTED:
            raise ValueError("scenario order or name changed")
        expected = {
            "operation": operation, "top_k": top_k,
            "words": len(words), "unique_words": len(set(words)),
            "lexemes": len(vocab), "max_parts": max_parts,
            "repetitions": 4 if name in ("dense_decide", "cold_construct") else 10,
            "exact_parity_cases": len(set(words)) * 8,
        }
        if any(row.get(k) != v or type(row.get(k)) is not int
               and isinstance(v, int) for k, v in expected.items()):
            raise ValueError(f"source cohort or exact-parity accounting changed: {name}")
        observations = row.get("timing_pairs_ns")
        if type(observations) is not list or len(observations) != 9:
            raise ValueError("not nine paired rounds")
        for pair in observations:
            if (type(pair) is not dict or set(pair) != {"baseline_ns", "candidate_ns"}
                    or any(type(v) is not int or v <= 0 for v in pair.values())):
                raise ValueError("malformed original timing pair")
        old_median = statistics.median(x["baseline_ns"] for x in observations)
        new_median = statistics.median(x["candidate_ns"] for x in observations)
        if (row.get("baseline_median_ns") != old_median
                or row.get("candidate_median_ns") != new_median
                or type(row.get("speedup")) is not float
                or not math.isclose(row["speedup"], old_median/new_median,
                                    rel_tol=1e-14, abs_tol=0.0)):
            raise ValueError("reported aggregate is not derived from original pairs")
        parity += row["exact_parity_cases"]
    if parity != 1096:
        raise ValueError("incomplete exact-output comparisons")
    return {
        "candidate_commit": receipt["candidate_commit"],
        "scenarios": len(rows), "paired_rounds": len(rows) * 9,
        "raw_timings": len(rows) * 9 * 2, "exact_output_comparisons": parity,
        "frozen_threshold_passed": any(
            x["speedup"] > 1.05 for x in rows
        ),
    }


def audit(path):
    return audit_object(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    directory = Path(__file__).resolve().parent
    for path in (
        directory / "receipt_026_initial.json",
        directory / "receipt_026_pickle_fixed.json",
    ):
        result = audit(path)
        print(path.name, json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
