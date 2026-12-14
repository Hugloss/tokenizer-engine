"""EXP029: paired two-core cold/warm reuse versus exact original WSD007 source.

Synthetic-only authored source. No publisher data, model training, external
services or hidden caches. Full model/snapshot parity precedes timing.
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

from tokenizer_engine.context_pair import PairOutcome
from tokenizer_engine.paired_binary_eval import (
    prepare_binary_evaluation, compare_binary_evaluations,
)
from tokenizer_engine.binary_gold_reuse import (
    compile_binary_gold_cohort, prepare_predictions_for_cohort,
)

ROOT = Path(__file__).resolve().parents[2]
WIDTHS = (1, 4, 8, 16)
N = 999
ROUNDS = 9
SOURCE_PATHS = (
    "src/tokenizer_engine/binary_gold_reuse.py",
    "src/tokenizer_engine/paired_binary_eval.py",
    "src/tokenizer_engine/context_pair.py",
    "experiments/binary_gold_reuse/benchmark.py",
    "tests/test_binary_gold_reuse.py",
)


def fixture():
    # Fixed pseudocases and predictions independent of any real Swedish row.
    ids = tuple(f"fictional:{i:04d}:" + ("🐎" if i%7==0 else "å")
                for i in range(N))
    gold = tuple(i%2==0 for i in range(N))
    predictions = tuple(
        tuple(None if (i+j*3)%29==0
              else bool((i*17+j*11+(i//7))%19 < 10)
              for i in range(N))
        for j in range(max(WIDTHS)))
    return ids,gold,predictions


def source_sha():
    return {path: hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def timed(fn):
    enabled=gc.isenabled()
    if enabled:
        gc.disable()
    try:
        start=time.perf_counter_ns()
        value=fn()
        return time.perf_counter_ns()-start,value
    finally:
        if enabled:
            gc.enable()


def reference(ids,gold,predictions,width):
    result=[]
    for preds in predictions[:width]:
        rows=(PairOutcome(case_id, label, predicted)
              for case_id,label,predicted in zip(ids,gold,preds))
        result.append(prepare_binary_evaluation(rows,"fictional-EXP029-source-v1"))
    return tuple(result)


def make_source(ids,gold):
    return prepare_binary_evaluation(
        (PairOutcome(case_id,label,None) for case_id,label in zip(ids,gold)),
        "fictional-EXP029-source-v1")


def build_cold(ids,gold,predictions,width):
    compiled=compile_binary_gold_cohort(make_source(ids,gold))
    return tuple(prepare_predictions_for_cohort(compiled,p)
                 for p in predictions[:width])


def build_warm(compiled,predictions,width):
    return tuple(prepare_predictions_for_cohort(compiled,p)
                 for p in predictions[:width])


def checksum(snapshots):
    return tuple((snap.size,snap.gold_sha256,snap.decision_sha256)
                 for snap in snapshots)


def summarize(pairs):
    old=statistics.median(p["repeated_source_ns"] for p in pairs)
    cold=statistics.median(p["compiled_cold_ns"] for p in pairs)
    warm=statistics.median(p["compiled_warm_ns"] for p in pairs)
    return {
        "repeated_source_median_ns":old,
        "compiled_cold_median_ns":cold,
        "compiled_warm_median_ns":warm,
        "compiled_cold_speedup":old/cold,
        "compiled_warm_speedup_excluding_build":old/warm,
        "compiled_cold_regression":cold>old,
        "compiled_warm_regression":warm>old,
        "cold_meets_1_05x_gate":old/cold>=1.05,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if len(args.source_commit)!=40 or any(c not in "0123456789abcdef"
                                             for c in args.source_commit):
        parser.error("frozen full Git commit required")
    if args.output.exists():
        parser.error("refuse to overwrite any original receipt")
    affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else []
    if len(affinity)!=2 or os.environ.get("PYTHONHASHSEED")!="0":
        raise RuntimeError("require exactly two CPU affinity cores and hash seed 0")
    hashes=source_sha()
    ids,gold,predictions=fixture()
    prepared=compile_binary_gold_cohort(make_source(ids,gold))
    first_source_ns, fresh_source = timed(lambda: make_source(ids,gold))
    first_compile_ns, first_compiled=timed(lambda: compile_binary_gold_cohort(fresh_source))
    if first_compiled != prepared:
        raise AssertionError("candidate gold preparation changed source identity")
    evidence=[]
    for width in WIDTHS:
        ref=reference(ids,gold,predictions,width)
        cold=build_cold(ids,gold,predictions,width)
        warm=build_warm(prepared,predictions,width)
        if ref!=cold or ref!=warm or checksum(ref)!=checksum(cold):
            raise AssertionError("original snapshot parity failed before timing")
        # Paired comparisons must also be exact, not only SHA-equivalent.
        for j in range(width):
            lhs=compare_binary_evaluations(ref[0],ref[j])
            rhs=compare_binary_evaluations(warm[0],warm[j])
            if lhs!=rhs:
                raise AssertionError("original paired exact result differs")
        target=checksum(ref)
        pairs=[]
        for i in range(ROUNDS):
            if i%2==0:
                baseline_ns,a=timed(lambda: reference(ids,gold,predictions,width))
                cold_ns,b=timed(lambda: build_cold(ids,gold,predictions,width))
                order="repeated,cold"
            else:
                cold_ns,b=timed(lambda: build_cold(ids,gold,predictions,width))
                baseline_ns,a=timed(lambda: reference(ids,gold,predictions,width))
                order="cold,repeated"
            warm_ns,c=timed(lambda: build_warm(prepared,predictions,width))
            if checksum(a)!=target or checksum(b)!=target or checksum(c)!=target:
                raise AssertionError("timed model outputs/IDs drifted")
            pairs.append({"pair":i,"order":order,
                          "repeated_source_ns":baseline_ns,
                          "compiled_cold_ns":cold_ns,"compiled_warm_ns":warm_ns,
                          "model_count_checksum":width,
                          "full_output_sha256":hashlib.sha256(
                              json.dumps(target,separators=(",",":")).encode()
                          ).hexdigest()})
        evidence.append({
            "width":width,
            "original_cases":N,
            "model_snapshot_sha256":hashlib.sha256(
                json.dumps(target,separators=(",",":")).encode()
            ).hexdigest(),
            "paired_timings":pairs,
            "summary":summarize(pairs),
        })
        print(json.dumps({"width":width,"summary":evidence[-1]["summary"]},
                         sort_keys=True),flush=True)
    if hashes!=source_sha():
        raise AssertionError("source changed during benchmark")
    receipt={
        "study":"EXP029",
        "scope":"synthetic_binary_cohort_component_only_no_model_fits",
        "source_commit":args.source_commit,
        "source_sha256":hashes,
        "python":platform.python_version(),
        "hash_seed":"0","cpu_affinity":affinity,
        "original_cases":N,
        "widths":list(WIDTHS),"rounds":ROUNDS,
        "first_original_source_preparation_ns":first_source_ns,
        "first_cohort_compile_ns":first_compile_ns,
        "gold_sha256":prepared.gold_sha256,
        "source_case_ids_sha256":hashlib.sha256(json.dumps(
            prepared.case_ids,ensure_ascii=False,separators=(",",":")
        ).encode()).hexdigest(),
        "arms":evidence,
        "original_swedish_examples_or_model_fits":0,
        "language_model_quality_claim":False,
    }
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as file:
        json.dump(receipt,file,sort_keys=True,ensure_ascii=False,
                  separators=(",",":"),allow_nan=False)
        file.write("\n")
    return receipt


if __name__=="__main__":
    main()
