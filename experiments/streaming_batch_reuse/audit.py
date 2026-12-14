"""Independent EXP033 cold-batch receipt audit against original Git objects.

Recompute full raw sample medians, speedups, source identities, cohort identity,
physical source-position accounting and the unfavorable all-unique control.
This is component evidence, not a real-language or LM model-quality result.
"""

from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

from benchmark import BASELINE, ROUNDS, REPEATED, SOURCES, cohort_sha, workloads

EXPECTED_CANDIDATE = "bd0ab0bdf79ec2d34af8e4b1ea4648f6fb3be04f"
ROOT = Path(__file__).resolve().parents[2]


def git_file(commit, path):
    return subprocess.check_output(
        ["git","show",f"{commit}:{path}"],cwd=ROOT,
    )


def inspect(data):
    if (type(data) is not dict or data.get("study")!="EXP033"
            or data.get("candidate_commit")!=EXPECTED_CANDIDATE
            or data.get("baseline_commit")!=BASELINE
            or data.get("hash_seed")!="0"
            or data.get("rounds")!=ROUNDS):
        raise ValueError("Original EXP033 source identity, rounds or seed changed")
    if (type(data.get("python")) is not str
            or not data["python"].startswith("3.11.")):
        raise ValueError("Wrong pinned Python environment")
    cores=data.get("affinity_cores")
    if (type(cores) is not list or len(cores)!=2
            or any(type(c) is not int or c<0 for c in cores)
            or cores[0]>=cores[1]):
        raise ValueError("Expected two distinct measured CPU affinity cores")
    # Require the *tested* benchmark implementation and corpus generator,
    # not a copy reconstructed from later comments or an edited script.
    benchmark_path="experiments/streaming_batch_reuse/benchmark.py"
    if git_file(EXPECTED_CANDIDATE,benchmark_path)!=(ROOT/benchmark_path).read_bytes():
        raise ValueError("Original frozen benchmark source changed")
    source_hashes=data.get("source_sha256")
    if type(source_hashes) is not dict or set(source_hashes)!=set(SOURCES):
        raise ValueError("Original source hash inventory incomplete")
    unchanged=frozenset(SOURCES)-{"src/tokenizer_engine/streaming_batch.py"}
    for path in SOURCES:
        actual=git_file(EXPECTED_CANDIDATE,path)
        if sha256(actual).hexdigest()!=source_hashes[path]:
            raise ValueError(f"{path}: source hash mismatch")
        if path in unchanged and actual!=git_file(BASELINE,path):
            raise ValueError(f"{path}: historical source implementation modified")
    if data.get("selected_cohort_sha256")!=cohort_sha():
        raise ValueError("Original selected cohort identity changed")

    rows=data.get("scenarios")
    grid=workloads()
    if type(rows) is not list or len(rows)!=len(grid):
        raise ValueError("Incomplete original scenario grid")
    exact=0
    original_samples=0
    observations=[]
    for row,(name,vocab,words,max_parts) in zip(rows,grid):
        if type(row) is not dict or row.get("name")!=name:
            raise ValueError("Original scenario name/order mismatch")
        counts={
            "occurrences":len(words),
            "unique_words":len(set(words)),
            "repetitions":len(words)//len(set(words)),
            "lexemes":len(vocab),
            "max_parts":max_parts,
            "direct_source_callbacks":sum(map(len,words)),
            "batch_source_callbacks":sum(map(len,set(words))),
            "full_snapshot_and_k3_equalities":len(words)*2,
        }
        if any(type(row.get(key)) is not int or row[key]!=value
               for key,value in counts.items()):
            raise ValueError(f"{name}: source callbacks or public parity changed")
        samples=row.get("timing_pairs_ns")
        if type(samples) is not list or len(samples)!=ROUNDS:
            raise ValueError(f"{name}: missing paired original timings")
        if any(type(s) is not dict or set(s)!={"direct_ns","batch_ns"}
               or any(type(v) is not int or v<=0 for v in s.values())
               for s in samples):
            raise ValueError(f"{name}: malformed original timing pair")
        old=statistics.median(s["direct_ns"] for s in samples)
        new=statistics.median(s["batch_ns"] for s in samples)
        if (row.get("direct_median_ns")!=old
                or row.get("batch_median_ns")!=new
                or type(row.get("cold_batch_speedup")) is not float
                or not math.isclose(row["cold_batch_speedup"],old/new,
                                    rel_tol=1e-14)):
            raise ValueError(f"{name}: raw timing median/speedup mismatch")
        exact+=counts["full_snapshot_and_k3_equalities"]
        original_samples+=len(samples)*2
        observations.append({"name":name,
                             "original_speedup":row["cold_batch_speedup"],
                             "callbacks_saved":counts["direct_source_callbacks"]
                                               -counts["batch_source_callbacks"]})
    passed=all(row["cold_batch_speedup"]>=1.05
               for row in rows if row["name"] in REPEATED)
    if (type(data.get("repeated_cohorts_pass_guard")) is not bool
            or data["repeated_cohorts_pass_guard"]!=passed
            or data.get("all_exact_comparisons")!=exact
            or data.get("all_original_timing_samples")!=original_samples
            or exact!=408 or original_samples!=70):
        raise ValueError("Original total evidence or preregistered guard changed")
    return {
        "source_commit":EXPECTED_CANDIDATE,
        "full_original_timing_samples":original_samples,
        "exact_public_comparisons":exact,
        "meets_repeated_guard":passed,
        "original_unique_control":next(
            row["original_speedup"] for row in observations
            if row["name"]=="unique_control"),
        "cohorts":observations,
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    receipt=Path(__file__).with_name("receipt_033.json")
    print(json.dumps(audit(receipt),sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    sys.exit(main())
