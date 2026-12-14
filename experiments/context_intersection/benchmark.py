"""EXP036 frozen ABC native-intersection crossover, 2 CPUs per hash seed.

Run: PYTHONHASHSEED=0|123 PYTHONPATH=src:. python experiments/context_intersection/benchmark.py
No external datasets, trained models or optional runtime dependencies.
"""
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from experiments.context_set_reuse import benchmark as fixture
from experiments.context_intersection.candidate import compare_compiled_native
from tokenizer_engine.context_features import compare_prepared_contexts
from tokenizer_engine.context_sets import (
    compile_context_sets, compare_compiled_contexts
)

SEEDS=("0","123")
REPEATS=9
PAIRS=fixture.PAIRS
ROOT=Path(__file__).resolve().parents[2]


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def qualified_preflight():
    cpus=fixture.pin_two_cpus()
    hashseed=os.environ.get("PYTHONHASHSEED")
    if hashseed not in SEEDS:
        raise RuntimeError("expected exact frozen PYTHONHASHSEED 0 or 123")
    return cpus, hashseed


def parity_records(source,compiled):
    records=[]
    for i,j in PAIRS:
        for a,b in ((i,j),(j,i)):
            direct=compare_prepared_contexts(source[a],source[b])
            old=compare_compiled_contexts(compiled[a],compiled[b])
            new=compare_compiled_native(compiled[a],compiled[b])
            if not (direct==old==new and
                    direct.vector==fixture.independent(source[a],source[b])):
                raise AssertionError(f"mismatch at {a}, {b}")
            records.append([a,b,*direct.vector])
    return len(records),sha(records)


def timed_triplet(operations):
    if set(operations)!= {"direct","membership","native"}:
        raise ValueError("all three arms must be timed")
    for _ in range(3):
        values=[operations[name]() for name in
                ("direct","membership","native")]
        if not (values[0]==values[1]==values[2]):
            raise AssertionError("different numerical workloads")
    raw={name:[] for name in operations}
    was_gc=gc.isenabled()
    gc.disable()
    try:
        for round_index in range(REPEATS):
            names=("direct","membership","native")
            names=names[round_index%3:]+names[:round_index%3]
            for name in names:
                before=time.perf_counter_ns()
                got=operations[name]()
                elapsed=time.perf_counter_ns()-before
                if got!=values[0]:
                    raise AssertionError("timed result checksum changed")
                raw[name].append(elapsed)
    finally:
        if was_gc:
            gc.enable()
    median={key:statistics.median(v) for key,v in raw.items()}
    return {"raw_ns":raw,"median_ns":median,
            "direct_over_native":median["direct"]/median["native"],
            "membership_over_native":median["membership"]/median["native"],
            "direct_over_membership":median["direct"]/median["membership"]}


def execute():
    cpus,hashseed=qualified_preflight()
    original=fixture.make_prepared()
    cached=tuple(compile_context_sets(x) for x in original)
    checks,reference_digest=parity_records(original,cached)
    if checks!=512 or len(original)!=64 or len(PAIRS)!=256:
        raise AssertionError("frozen fixture changed")

    def direct_one():
        return sum(compare_prepared_contexts(original[i],original[j]).whole_jaccard
                   for i,j in PAIRS)

    def membership_one(cached_mentions):
        return sum(compare_compiled_contexts(cached_mentions[i],
                                             cached_mentions[j]).whole_jaccard
                   for i,j in PAIRS)

    def native_one(cached_mentions):
        return sum(compare_compiled_native(cached_mentions[i],
                                           cached_mentions[j]).whole_jaccard
                   for i,j in PAIRS)

    def direct_four():
        return sum(direct_one() for _ in range(4))

    def warm_membership():
        return sum(membership_one(cached) for _ in range(4))

    def warm_native():
        return sum(native_one(cached) for _ in range(4))

    def build_membership():
        built=tuple(compile_context_sets(x) for x in original)
        return sum(membership_one(built) for _ in range(4))

    def build_native():
        built=tuple(compile_context_sets(x) for x in original)
        return sum(native_one(built) for _ in range(4))

    def oneoff_membership():
        return sum(compare_compiled_contexts(
            compile_context_sets(original[i]),
            compile_context_sets(original[j])).whole_jaccard
                   for i,j in PAIRS)

    def oneoff_native():
        return sum(compare_compiled_native(
            compile_context_sets(original[i]),
            compile_context_sets(original[j])).whole_jaccard
                   for i,j in PAIRS)

    scenarios={
        "warm_four":{
            "direct":direct_four,
            "membership":warm_membership,
            "native":warm_native,
        },
        "build_included_four":{
            "direct":direct_four,
            "membership":build_membership,
            "native":build_native,
        },
        "oneoff_pair":{
            "direct":direct_one,
            "membership":oneoff_membership,
            "native":oneoff_native,
        },
    }
    runs={name:timed_triplet(arms) for name,arms in scenarios.items()}
    source_sha={
        path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
        for path in (
            "src/tokenizer_engine/context_sets.py",
            "experiments/context_intersection/candidate.py",
            "experiments/context_intersection/benchmark.py",
        )
    }
    receipt={
        "study":"EXP036","protocol":1,"hashseed":hashseed,
        "affinity":list(cpus),"python":platform.python_version(),
        "commit":os.environ.get("GITHUB_SHA","unverified-local"),
        "fixture_sha256":sha({"texts":fixture.TEXTS,"pairs":fixture.PAIRS}),
        "fixture_module_sha256":hashlib.sha256(
            (ROOT/"experiments/context_set_reuse/benchmark.py").read_bytes()
        ).hexdigest(),
        "source_sha256":source_sha,"context_count":64,"pair_count":256,
        "consumers":4,"reference_checks":checks,
        "reference_sha256":reference_digest,
        "runs":runs,
    }
    receipt["raw_timing_sha256"]=sha({
        name:row["raw_ns"] for name,row in runs.items()
    })
    return receipt


if __name__=="__main__":
    print("EXP036_RECEIPT_JSON="+canonical(execute()).decode("utf-8"),
          flush=True)
