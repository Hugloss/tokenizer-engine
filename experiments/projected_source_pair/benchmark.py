"""EXP049 frozen original exact projected-missing-source paired benchmark.

Run: PYTHONHASHSEED=0|123 PYTHONPATH=src:. python experiments/projected_source_pair/benchmark.py
No external datasets, pretrained model, publisher identifiers or downloads.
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
from experiments.projected_source_pair.candidate import (
    compile_projected_compact_source_pair,
)
from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from experiments.compact_source_pair.benchmark import fixture


ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
ROUND_COUNT=9
CLAUSE_COUNT=768
MENTIONS=128
PAIRS=256
FAMILIES=("unique_loss","shared_loss","no_loss")
SCENARIOS=("warm_256","cold_256","cold_one")


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def pin_two():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("two-CPU affinity not supported")
    available=sorted(os.sched_getaffinity(0))
    if len(available)<2:
        raise RuntimeError("fewer than two allowed CPUs")
    cpus=tuple(available[:2])
    os.sched_setaffinity(0,set(cpus))
    if set(os.sched_getaffinity(0))!=set(cpus):
        raise RuntimeError("failed strict two-CPU affinity")
    return cpus


def _variants(a,b,origleft,origright):
    shared_left=tuple(a.mentions(f"gemensam{i:04d}")[0]
                      for i in range(0,CLAUSE_COUNT,6))
    shared_right=tuple(b.mentions(f"gemensam{i:04d}")[0]
                       for i in range(0,CLAUSE_COUNT,6))
    no_left=a.mentions("bilade")[::6]
    no_right=b.mentions("bilade")[::6]
    variants={
        "unique_loss":(origleft,origright),
        "shared_loss":(shared_left,shared_right),
        "no_loss":(no_left,no_right),
    }
    for name,(left,right) in variants.items():
        if len(left)!=MENTIONS or len(right)!=MENTIONS:
            raise AssertionError(f"frozen {name} has wrong focus count")
    return variants


def _reference(a,b,left,right,ca,cb,old,projected,schedule):
    ac=tuple(ca.prepare(m) for m in left)
    bc=tuple(cb.prepare(m) for m in right)
    ap=tuple(projected.bind(m) for m in ac)
    bp=tuple(projected.bind(m) for m in bc)
    refa=tuple(prepare_mention_context(a,m) for m in left)
    refb=tuple(prepare_mention_context(b,m) for m in right)
    if any(x.materialize_prepared()!=y for x,y in zip(ac,refa)):
        raise AssertionError("left prepared/source mismatch")
    if any(x.materialize_prepared()!=y for x,y in zip(bc,refb)):
        raise AssertionError("right prepared/source mismatch")
    records=[]
    for i,j in schedule:
        for x,y in ((i,j),(j,i)):
            legacy=compare_prepared_contexts(refa[x],refb[y])
            standard=old.compare(ac[x],bc[y])
            direct=compare_compact_contexts(ac[x],bc[y])
            optimized=projected.compare(ap[x],bp[y])
            reversed_result=projected.compare(bp[y],ap[x])
            if not legacy==standard==direct==optimized==reversed_result:
                raise AssertionError(f"nine-vector mismatch at {x},{y}")
            records.append((x,y,*legacy.vector))
    return ac,bc,ap,bp,{
        "parity_vectors":len(records),
        "parity_sha256":sha(records),
        "left_missing_total":sum(len(x.missing_full_types) for x in ac),
        "right_missing_total":sum(len(x.missing_full_types) for x in bc),
        "left_shared_missing_total":sum(len(x.missing_shared_types) for x in ap),
        "right_shared_missing_total":sum(len(x.missing_shared_types) for x in bp),
    }


def _timed(first,second):
    expected=first()
    for _ in range(3):
        if first()!=expected or second()!=expected:
            raise AssertionError("paired arms differ in complete feature vector checksum")
    raw={"original":[],"projected":[]}
    was_gc=gc.isenabled()
    gc.disable()
    try:
        for k in range(ROUND_COUNT):
            arms=(("original",first),("projected",second))
            if k%2:
                arms=arms[::-1]
            for name,fn in arms:
                started=time.perf_counter_ns()
                got=fn()
                raw[name].append(time.perf_counter_ns()-started)
                if got!=expected:
                    raise AssertionError("timed full-feature checksum drift")
    finally:
        if was_gc:
            gc.enable()
    median={name:statistics.median(times) for name,times in raw.items()}
    return {"raw_ns":raw,"median_ns":median,
            "original_over_projected":median["original"]/median["projected"]}


def execute():
    cpus=pin_two()
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in SEEDS:
        raise RuntimeError("frozen hash seeds must be 0 or 123")
    a,b,la,lb,_=fixture()
    ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
    standard=compile_compact_source_pair(ca,cb)
    projected=compile_projected_compact_source_pair(ca,cb)
    if projected.common_vocabulary!=standard.common_vocabulary:
        raise AssertionError("source-pair common vocab changed")
    variants=_variants(a,b,la,lb)
    schedule=tuple((i%MENTIONS,(17*i+11)%MENTIONS) for i in range(PAIRS))
    cohorts={}
    measurements={}

    for name in FAMILIES:
        left,right=variants[name]
        ac,bc,ap,bp,checks=_reference(
            a,b,left,right,ca,cb,standard,projected,schedule
        )
        if checks["parity_vectors"]!=512:
            raise AssertionError("incomplete full-feature parity")
        cohorts[name]=checks

        def original_many():
            return sum(sum(standard.compare(ac[i],bc[j]).vector)
                       for i,j in schedule)

        def projected_warm():
            return sum(sum(projected.compare(ap[i],bp[j]).vector)
                       for i,j in schedule)

        def projected_cold():
            xa=tuple(projected.bind(x) for x in ac)
            xb=tuple(projected.bind(x) for x in bc)
            return sum(sum(projected.compare(xa[i],xb[j]).vector)
                       for i,j in schedule)

        def original_one():
            return sum(standard.compare(ac[0],bc[0]).vector)

        def projected_one():
            xa=projected.bind(ac[0])
            xb=projected.bind(bc[0])
            return sum(projected.compare(xa,xb).vector)

        measurements[f"{name}:warm_256"]=_timed(original_many,projected_warm)
        measurements[f"{name}:cold_256"]=_timed(original_many,projected_cold)
        measurements[f"{name}:cold_one"]=_timed(original_one,projected_one)

    paths=(
        "experiments/projected_source_pair/benchmark.py",
        "src/tokenizer_engine/projected_source_pair.py",
        "src/tokenizer_engine/compact_source_pair.py",
        "src/tokenizer_engine/compact_context.py",
        "experiments/compact_source_pair/benchmark.py",
    )
    receipt={
        "study":"EXP049","protocol":1,
        "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
        "python":platform.python_version(),"hashseed":seed,
        "cpus":list(cpus),
        "clause_count":CLAUSE_COUNT,
        "mentions_per_source":MENTIONS,
        "pairs":PAIRS,"source_a_sha256":a.sha256,"source_b_sha256":b.sha256,
        "source_vocab_left":len(ca.vocabulary),
        "source_vocab_right":len(cb.vocabulary),
        "common_vocab_types":len(standard.common_vocabulary),
        "fixture_sha256":sha({
            "texta":a.text,"textb":b.text,
            "mentions":{name:[
                [(m.start,m.end,m.surface) for m in v[0]],
                [(m.start,m.end,m.surface) for m in v[1]],
            ] for name,v in variants.items()},
            "schedule":schedule,
        }),
        "files_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in paths
        },
        "families":list(FAMILIES),"scenarios":list(SCENARIOS),
        "original_raw_observations":len(FAMILIES)*len(SCENARIOS)*ROUND_COUNT*2,
        "cohorts":cohorts,
        "timings":measurements,
    }
    receipt["raw_timing_sha256"]=sha({
        name:row["raw_ns"] for name,row in measurements.items()
    })
    return receipt


if __name__=="__main__":
    print("EXP049_RECEIPT_JSON="+canonical(execute()).decode("utf-8"),
          flush=True)
