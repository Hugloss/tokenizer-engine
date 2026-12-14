"""WSD006 predeclared synthetic context-feature reuse cost (not WSD accuracy).

Compares naive per-consumer feature rebuilding with caller-owned snapshots
across four consumers. Sources are fixed independent fictional sentences.
Record all nine paired cold/warm timing observations, not just medians.
"""
import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)

SIZE = 128
CONSUMERS = 4
ROUNDS = 9


def fixed_pairs():
    vocab = ("skog", "väg", "golv", "hus", "åker", "snö", "stål", "vår", "🐎")
    result = []
    for i in range(SIZE):
        before = vocab[i%len(vocab)]
        after = vocab[(i*3+1)%len(vocab)]
        first = f"Den {before} bilade till {after} genom staden."
        second = f"Vi {after} bilade upp {before} hemma idag."
        doc1, doc2 = ContextDocument.from_text(first), ContextDocument.from_text(second)
        a, b = first.index("bilade"), second.index("bilade")
        result.append((doc1, TextSpan(a,a+6,"bilade"),
                       doc2, TextSpan(b,b+6,"bilade")))
    return tuple(result)


def measured(fn):
    prev = gc.isenabled()
    if prev:
        gc.disable()
    try:
        start = time.perf_counter_ns()
        checksum = fn()
        return time.perf_counter_ns()-start, checksum
    finally:
        if prev:
            gc.enable()


def prebuild(rows):
    return tuple((prepare_mention_context(d1,s1),
                  prepare_mention_context(d2,s2))
                 for d1,s1,d2,s2 in rows)


def scored(prepared):
    count = 0.
    for left,right in prepared:
        score = compare_prepared_contexts(left,right).vector
        count += sum(score)
    return count


def baseline(rows):
    return sum(scored(prebuild(rows)) for _ in range(CONSUMERS))


def cached(rows):
    once = prebuild(rows)
    return sum(scored(once) for _ in range(CONSUMERS))


def reused(prepared):
    return sum(scored(prepared) for _ in range(CONSUMERS))


def summary(pairs):
    base = statistics.median(x["baseline_ns"] for x in pairs)
    cold = statistics.median(x["cached_cold_ns"] for x in pairs)
    warm = statistics.median(x["reused_warm_ns"] for x in pairs)
    return {
        "baseline_ns": base, "source_once_cold_ns": cold,
        "reuse_warm_ns": warm,
        "cold_speedup": base/cold,
        "warm_speedup_excluding_build": base/warm,
        "cold_regression": cold > base,
        "warm_regression": warm > base,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("refuse to overwrite original paired timings")
    if len(args.source_commit)!=40 or any(c not in "0123456789abcdef"
                                             for c in args.source_commit):
        parser.error("frozen source commit required")
    cpu = sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else []
    if len(cpu)!=2 or os.environ.get("PYTHONHASHSEED")!="0":
        raise RuntimeError("two-core affinity and PYTHONHASHSEED=0 required")
    rows = fixed_pairs()
    prepared = prebuild(rows)
    raw = baseline(rows)
    if not abs(raw-reused(prepared)) <= 1e-12 or not abs(raw-cached(rows)) <= 1e-12:
        raise AssertionError("candidate feature vector arithmetic changed")
    first_prep_ns,check = measured(lambda: prebuild(rows))
    if len(check)!=SIZE:
        raise AssertionError("source preparation produced wrong number")
    timings = []
    for i in range(ROUNDS):
        if i%2 == 0:
            baseline_ns, a = measured(lambda: baseline(rows))
            cold_ns, b = measured(lambda: cached(rows))
            order = "baseline,cold"
        else:
            cold_ns, b = measured(lambda: cached(rows))
            baseline_ns, a = measured(lambda: baseline(rows))
            order = "cold,baseline"
        warm_ns,c = measured(lambda: reused(prepared))
        if not abs(a-b)<=1e-12 or not abs(a-c)<=1e-12:
            raise AssertionError("timed feature values differ")
        timings.append({
            "pair":i,"order":order,
            "baseline_ns":baseline_ns, "cached_cold_ns":cold_ns,
            "reused_warm_ns":warm_ns,
        })
    # Hash only benchmark-generated feature summaries, not sentence strings.
    refs = [compare_prepared_contexts(a,b).vector for a,b in prepared]
    feature_sha = hashlib.sha256(json.dumps(refs,separators=(",",":")).encode()).hexdigest()
    result = {
        "kind":"WSD006_synthetic_context_reuse_component",
        "source_commit":args.source_commit,
        "hash_seed":"0","cpu_affinity":cpu,
        "python":platform.python_version(),
        "authored_fictional_pairs":SIZE,
        "consumers_per_pair":CONSUMERS,
        "rounds":ROUNDS,
        "first_preparation_ns_single_observation":first_prep_ns,
        "feature_sha256":feature_sha,
        "timings":timings,
        "summary":summary(timings),
        "source_or_real_swedish_quality_claim":False,
    }
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,separators=(",",":"),allow_nan=False)
        file.write("\n")
    print("SYNTHETIC_REUSE_SUMMARY="+json.dumps(result["summary"],sort_keys=True))


if __name__=="__main__":
    main()
