"""EXP048: two-core, nine-count cold source-pair crossover (research only).

Run:
  PYTHONHASHSEED=0|123 PYTHONPATH=src:. python experiments/source_pair_crossover/benchmark.py

Uses only authored fictional text; leaves library and original receipts unchanged.
"""
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.compact_context import (
    compile_compact_context_source, compare_compact_contexts,
)
from tokenizer_engine.compact_source_pair import compile_compact_source_pair
from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from tokenizer_engine.sense_router import ContextDocument
from experiments.compact_source_pair.benchmark import fixture as large_fixture


ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
REPEATS=(1,2,4,8,16,32,64,128,256)
ROUNDS=9
PAIRS_PER_COHORT=256
FAMILIES=("large_overlap","large_disjoint","small_overlap")


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def pin_two():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("two-CPU affinity unavailable")
    available=sorted(os.sched_getaffinity(0))
    if len(available)<2:
        raise RuntimeError("fewer than two allowed CPUs")
    cpus=tuple(available[:2])
    os.sched_setaffinity(0,set(cpus))
    if set(os.sched_getaffinity(0))!=set(cpus):
        raise RuntimeError("could not pin two cores")
    return cpus


def _mentions(doc,unique_root,clauses,stride):
    common=doc.mentions("bilade")[::stride]
    unique=tuple(doc.mentions(f"{unique_root}{i:04d}")[0]
                 for i in range(0,clauses,stride))
    result=tuple(m for pair in zip(common,unique) for m in pair)
    if len(result)!=2*(clauses//stride):
        raise AssertionError("incorrect number of original annotations")
    return result


def make_families():
    doca,docb,la,lb,_=large_fixture()
    changed_b=docb.text.replace("gemensam","avskildx")
    if changed_b==docb.text:
        raise AssertionError("large disjoint fixture was unchanged")
    disjoint=ContextDocument.from_text(changed_b)
    db_mentions=_mentions(disjoint,"uniktB",768,12)

    small_a=ContextDocument.from_text(" ".join(
        f"Åsa bilade uniktA{i:04d} gemensam{i:04d} väg."
        for i in range(48)
    ))
    small_b=ContextDocument.from_text(" ".join(
        f"🐎 bilade uniktB{i:04d} gemensam{i:04d} skog."
        for i in range(48)
    ))
    sa_mentions=_mentions(small_a,"uniktA",48,3)
    sb_mentions=_mentions(small_b,"uniktB",48,3)
    return {
        "large_overlap":(doca,docb,la,lb),
        "large_disjoint":(doca,disjoint,la,db_mentions),
        "small_overlap":(small_a,small_b,sa_mentions,sb_mentions),
    }


def pair_schedule(count):
    return tuple((i%count,(17*i+11)%count)
                 for i in range(PAIRS_PER_COHORT))


def parity(doc_a,doc_b,ma,mb,ca,cb,compiled,timed_pairs):
    la=tuple(ca.prepare(m) for m in ma)
    rb=tuple(cb.prepare(m) for m in mb)
    reference_a=tuple(prepare_mention_context(doc_a,m) for m in ma)
    reference_b=tuple(prepare_mention_context(doc_b,m) for m in mb)
    if any(x.materialize_prepared()!=y for x,y in zip(la,reference_a)):
        raise AssertionError("left source/prepared parity failed")
    if any(x.materialize_prepared()!=y for x,y in zip(rb,reference_b)):
        raise AssertionError("right source/prepared parity failed")
    # 256 timed-pair cases PLUS 256 distinct grid controls even when
    # the small fixture's timed sequence repeats original pairs.
    n=len(ma)
    extra=tuple(((i//n)%n,i%n) for i in range(PAIRS_PER_COHORT))
    records=[]
    for i,j in (*timed_pairs,*extra):
        direct=compare_compact_contexts(la[i],rb[j])
        cached=compiled.compare(la[i],rb[j])
        original=compare_prepared_contexts(reference_a[i],reference_b[j])
        if not (direct==cached==original
                and cached==compiled.compare(rb[j],la[i])):
            raise AssertionError(f"full nine-feature parity changed: {i},{j}")
        records.append((i,j,*original.vector))
    return la,rb,{
        "parity_vectors":len(records),
        "parity_sha256":sha(records),
        "left_source_sha256":doc_a.sha256,
        "right_source_sha256":doc_b.sha256,
        "shared_type_count":compiled.common_type_count,
        "left_type_count":len(ca.vocabulary),
        "right_type_count":len(cb.vocabulary),
        "mention_count":len(ma),
        "pair_schedule_sha256":sha(timed_pairs),
    }


def timed(direct,cached):
    expected=direct()
    for _ in range(3):
        if direct()!=expected or cached()!=expected:
            raise AssertionError("original paired checksum differs")
    originals={"direct":[],"paired":[]}
    was_gc=gc.isenabled()
    gc.disable()
    try:
        for i in range(ROUNDS):
            tasks=(("direct",direct),("paired",cached))
            if i%2:
                tasks=tasks[::-1]
            for arm,fn in tasks:
                start=time.perf_counter_ns()
                got=fn()
                originals[arm].append(time.perf_counter_ns()-start)
                if got!=expected:
                    raise AssertionError("timed full-feature checksum changed")
    finally:
        if was_gc:
            gc.enable()
    medians={arm:statistics.median(times) for arm,times in originals.items()}
    return {"raw_ns":originals,"median_ns":medians,
            "direct_over_paired":medians["direct"]/medians["paired"]}


def execute():
    cpus=pin_two()
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in SEEDS:
        raise RuntimeError("hashseed must be 0 or 123")
    families=make_families()
    cases={}
    timings={}
    for name in FAMILIES:
        doca,docb,ma,mb=families[name]
        if len(ma)!=len(mb):
            raise AssertionError("source pair mention counts differ")
        ca,cb=compile_compact_context_source(doca),compile_compact_context_source(docb)
        pair=compile_compact_source_pair(ca,cb)
        scheduled=pair_schedule(len(ma))
        left,right,meta=parity(doca,docb,ma,mb,ca,cb,pair,scheduled)
        cases[name]=meta

        def checksum_direct(pairs):
            return sum(sum(compare_compact_contexts(left[i],right[j]).vector)
                       for i,j in pairs)

        def checksum_compiled(pairs):
            prepared=compile_compact_source_pair(ca,cb)
            return sum(sum(prepared.compare(left[i],right[j]).vector)
                       for i,j in pairs)

        for count in REPEATS:
            task=scheduled[:count]
            timings[f"{name}:{count}"]=timed(
                lambda pairs=task:checksum_direct(pairs),
                lambda pairs=task:checksum_compiled(pairs)
            )

    paths=(
        "experiments/source_pair_crossover/benchmark.py",
        "experiments/compact_source_pair/benchmark.py",
        "src/tokenizer_engine/compact_source_pair.py",
        "src/tokenizer_engine/compact_context.py",
    )
    receipt={
        "study":"EXP048","protocol":1,
        "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
        "python":platform.python_version(),"hashseed":seed,
        "cpus":list(cpus),"families":list(FAMILIES),
        "repeats":list(REPEATS),
        "original_raw_observations":len(FAMILIES)*len(REPEATS)*ROUNDS*2,
        "cases":cases,
        "files_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in paths
        },
        "timings":timings,
    }
    receipt["raw_timing_sha256"]=sha({
        name:row["raw_ns"] for name,row in timings.items()
    })
    return receipt


if __name__=="__main__":
    print("EXP048_RECEIPT_JSON="+canonical(execute()).decode("utf-8"),
          flush=True)
