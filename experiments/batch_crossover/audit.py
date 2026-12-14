"""Audit EXP035 original, unselected cold crossover timings and memory probes.

Verify source and dataset identities against actual Git objects, recompute
all raw medians, record every negative control and reject forged summaries.
This does not independently remeasure memory or establish production gains.
"""

from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

from benchmark import (BASELINE, FACTORS, ROUNDS, ROOT, SOURCE_FILES,
                       cohort_sha, workloads)

EXPECTED_CANDIDATE="03a841e7c0e2781228649ec728ccc74311b234f0"
MEMORY_NAMES=frozenset({
    "sparse_x1","sparse_x4","sparse_x8",
    "dense_x1","dense_x4","dense_x8",
})


def git_file(commit,path):
    return subprocess.check_output(
        ["git","show",f"{commit}:{path}"],cwd=ROOT,
    )


def inspect(data):
    if (type(data) is not dict or data.get("study")!="EXP035"
            or data.get("baseline_commit")!=BASELINE
            or data.get("candidate_commit")!=EXPECTED_CANDIDATE
            or data.get("hash_seed")!="0"
            or data.get("rounds")!=ROUNDS):
        raise ValueError("Frozen experiment source, seed or rounds mismatch")
    if (type(data.get("python")) is not str
            or not data["python"].startswith("3.11.")):
        raise ValueError("Frozen Python version changed")
    cores=data.get("affinity_cores")
    if (type(cores) is not list or len(cores)!=2
            or any(type(c) is not int or c<0 for c in cores)
            or cores[0]>=cores[1]):
        raise ValueError("Frozen two-core CPU affinity invalid")
    tested="experiments/batch_crossover/benchmark.py"
    if git_file(EXPECTED_CANDIDATE,tested)!=(ROOT/tested).read_bytes():
        raise ValueError("Tested original benchmark implementation changed")
    hashes=data.get("source_sha256")
    if type(hashes) is not dict or set(hashes)!=set(SOURCE_FILES):
        raise ValueError("Incomplete original source hash inventory")
    for path in SOURCE_FILES:
        candidate=git_file(EXPECTED_CANDIDATE,path)
        if sha256(candidate).hexdigest()!=hashes[path]:
            raise ValueError(f"{path}: original source SHA mismatch")
        if candidate!=git_file(BASELINE,path):
            raise ValueError(f"{path}: historical source implementation changed")
    if data.get("selected_cohort_sha256")!=cohort_sha():
        raise ValueError("Original authored cohort SHA changed")
    grid=workloads()
    rows=data.get("scenarios")
    if type(rows) is not list or len(rows)!=len(grid):
        raise ValueError("Missing complete original scenario grid")

    equality_total=0
    timing_total=0
    outcomes={}
    for row,(name,vocab,words,max_parts) in zip(rows,grid):
        if type(row) is not dict or row.get("name")!=name:
            raise ValueError("Original scenario name/order changed")
        counts={
            "occurrences":len(words),
            "unique_words":len(set(words)),
            "lexemes":len(vocab),
            "max_parts":max_parts,
            "direct_source_callbacks":sum(map(len,words)),
            "batch_source_callbacks":sum(map(len,set(words))),
            "full_snapshot_and_k3_equalities":len(words)*2,
        }
        if any(type(row.get(key)) is not int or row[key]!=value
               for key,value in counts.items()):
            raise ValueError(f"{name}: source callback or exact output evidence changed")
        samples=row.get("timing_pairs_ns")
        if (type(samples) is not list or len(samples)!=ROUNDS
                or any(type(sample) is not dict
                       or set(sample)!={"direct_ns","batch_ns"}
                       or any(type(v) is not int or v<=0 for v in sample.values())
                       for sample in samples)):
            raise ValueError(f"{name}: original raw timings missing or corrupted")
        old=statistics.median(s["direct_ns"] for s in samples)
        new=statistics.median(s["batch_ns"] for s in samples)
        if (row.get("direct_median_ns")!=old
                or row.get("batch_median_ns")!=new
                or type(row.get("cold_batch_speedup")) is not float
                or not math.isclose(row["cold_batch_speedup"],old/new,
                                    rel_tol=1e-14)):
            raise ValueError(f"{name}: raw timing medians or speedup changed")
        memory=row.get("separate_untimed_memory")
        if name in MEMORY_NAMES:
            if (type(memory) is not dict or set(memory)!={
                    "direct_peak_python_bytes","batch_peak_python_bytes"}
                    or any(type(v) is not int or v<=0 for v in memory.values())):
                raise ValueError(f"{name}: missing original allocation control")
        elif memory is not None:
            raise ValueError(f"{name}: unplanned allocation control")
        equality_total+=counts["full_snapshot_and_k3_equalities"]
        timing_total+=len(samples)*2
        outcomes[name]=row["cold_batch_speedup"]
    crossover=next((factor for factor in FACTORS
                    if outcomes[f"sparse_x{factor}"]>=1.05
                    and outcomes[f"dense_x{factor}"]>=1.05),None)
    if (data.get("all_original_timing_samples")!=timing_total
            or data.get("all_exact_comparisons")!=equality_total
            or data.get("both_cohort_first_gain_factor")!=crossover
            or timing_total!=154 or equality_total!=718):
        raise ValueError("Original total evidence or crossover reconstruction changed")
    return {
        "original_source_commit":EXPECTED_CANDIDATE,
        "original_timing_samples":timing_total,
        "exact_public_equalities":equality_total,
        "both_cohort_crossover_factor":crossover,
        "weak_repeat_control":outcomes["sparse_weak_1dup"],
        "sparse_unique_control":outcomes["sparse_x1"],
        "dense_unique_control":outcomes["dense_x1"],
        "original_scenarios":len(rows),
        "memory_cohorts":len(MEMORY_NAMES),
    }


def audit(path):
    return inspect(json.loads(Path(path).read_text(encoding="utf-8")))


def main():
    print(json.dumps(audit(Path(__file__).with_name("receipt_035.json")),
                     sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    sys.exit(main())
