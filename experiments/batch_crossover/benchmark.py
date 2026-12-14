"""EXP034: source-identical cold repeated-word crossover and allocations.

A full receipt is printed on one line, including unfavorable measurements.
No source, tokenizer model or routing behavior is changed by this experiment.
"""

import gc
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
import tracemalloc

from tokenizer_engine.streaming_batch import prepare_streaming_batch
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.streaming_prepared import prepare_streaming_compound

ROOT = Path(__file__).resolve().parents[2]
BASELINE = "6bb28df588115dbb58e9eb1bd075b762b10cfc92"
ROUNDS = 7
FACTORS = (1, 2, 3, 4, 8)
SOURCE_FILES = (
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/streaming_compounds.py",
    "src/tokenizer_engine/streaming_prepared.py",
    "src/tokenizer_engine/streaming_batch.py",
    "experiments/streaming_batch_reuse/benchmark.py",
)


def original_fixtures():
    path=ROOT/"experiments/streaming_batch_reuse/benchmark.py"
    spec=importlib.util.spec_from_file_location("_frozen_exp033_fixture", path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows=module.workloads()
    assert rows[0][0]=="sparse_repeat" and rows[1][0]=="dense_repeat"
    sparse=rows[0]
    dense=rows[1]
    assert len(set(sparse[2]))==16 and len(set(dense[2]))==3
    return sparse, dense


def workloads():
    sparse,dense=original_fixtures()
    cohorts=[]
    for group,row in (("sparse",sparse),("dense",dense)):
        _,vocab,repeated_words,max_parts=row
        uniques=tuple(dict.fromkeys(repeated_words))
        for factor in FACTORS:
            cohorts.append((f"{group}_x{factor}",vocab,uniques*factor,max_parts))
    _,vocab,raw,max_parts=sparse
    unique=tuple(dict.fromkeys(raw))
    cohorts.append(("sparse_weak_1dup",vocab,unique+(unique[0],),max_parts))
    return tuple(cohorts)


def cohort_sha():
    raw=[(name,sorted(vocab.items()),words,max_parts)
         for name,vocab,words,max_parts in workloads()]
    return sha256(json.dumps(raw,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


class CountedTokenizer(StreamingCompoundTokenizer):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.calls=[]

    def _edges(self,word,offset):
        self.calls.append((word,offset))
        return super()._edges(word,offset)


def direct(tokenizer,words):
    prepared=tuple(prepare_streaming_compound(tokenizer,word)
                   for word in words)
    return tuple((p.snapshot,p.decision_top_k(3)) for p in prepared)


def batch(tokenizer,words):
    prepared=prepare_streaming_batch(tokenizer,iter(words))
    return tuple((prepared.at(i).snapshot,prepared.at(i).decision_top_k(3))
                 for i in range(len(words)))


def peak_allocated_bytes(tokenizer,words,fn):
    gc.collect()
    tracemalloc.start()
    try:
        result=fn(tokenizer,words)
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    # Keep outputs materialized through peak to include retained outputs.
    if len(result)!=len(words):
        raise AssertionError("Unequal output size in allocation control")
    return peak


def main():
    if os.environ.get("PYTHONHASHSEED")!="0":
        raise RuntimeError("Frozen experiment needs PYTHONHASHSEED=0")
    available=sorted(os.sched_getaffinity(0))
    if len(available)<2:
        raise RuntimeError("Two affinity cores unavailable")
    cores=available[:2]
    os.sched_setaffinity(0,cores)
    if len(os.sched_getaffinity(0))!=2:
        raise RuntimeError("Unable to pin exactly 2 cores")
    candidate=subprocess.check_output(
        ["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    receipt={
        "study":"EXP034","baseline_commit":BASELINE,
        "candidate_commit":candidate,"python":sys.version.split()[0],
        "hash_seed":os.environ["PYTHONHASHSEED"],
        "affinity_cores":cores,"rounds":ROUNDS,
        "selected_cohort_sha256":cohort_sha(),
        "source_sha256":{
            path:sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCE_FILES
        },
        "scenarios":[],
    }
    for name,vocab,words,max_parts in workloads():
        tok=CountedTokenizer(vocab,max_parts=max_parts)
        tok.calls.clear()
        expected=direct(tok,words)
        direct_callbacks=len(tok.calls)
        tok.calls.clear()
        observed=batch(tok,words)
        batch_callbacks=len(tok.calls)
        if observed!=expected:
            raise AssertionError(f"{name}: mismatched full decisions")
        if direct_callbacks!=sum(map(len,words)):
            raise AssertionError(f"{name}: wrong direct physical callbacks")
        if batch_callbacks!=sum(map(len,set(words))):
            raise AssertionError(f"{name}: wrong batch physical callbacks")
        pairs=[]
        for round_id in range(ROUNDS):
            values={}
            arms=("direct","batch") if round_id%2==0 else ("batch","direct")
            for arm in arms:
                started=time.perf_counter_ns()
                result=direct(tok,words) if arm=="direct" else batch(tok,words)
                values[arm+"_ns"]=time.perf_counter_ns()-started
                if result!=expected:
                    raise AssertionError(f"{name}: timed outputs drifted")
            pairs.append(values)
        direct_med=statistics.median(s["direct_ns"] for s in pairs)
        batch_med=statistics.median(s["batch_ns"] for s in pairs)
        memory=None
        if name in {
            "sparse_x1","sparse_x4","sparse_x8",
            "dense_x1","dense_x4","dense_x8",
        }:
            memory={
                "direct_peak_python_bytes":peak_allocated_bytes(tok,words,direct),
                "batch_peak_python_bytes":peak_allocated_bytes(tok,words,batch),
            }
        receipt["scenarios"].append({
            "name":name, "occurrences":len(words),
            "unique_words":len(set(words)), "lexemes":len(vocab),
            "max_parts":max_parts,
            "direct_source_callbacks":direct_callbacks,
            "batch_source_callbacks":batch_callbacks,
            "full_snapshot_and_k3_equalities":len(words)*2,
            "timing_pairs_ns":pairs, "direct_median_ns":direct_med,
            "batch_median_ns":batch_med,
            "cold_batch_speedup":direct_med/batch_med,
            "separate_untimed_memory":memory,
        })
    receipt["all_original_timing_samples"]=len(receipt["scenarios"])*ROUNDS*2
    receipt["all_exact_comparisons"]=sum(
        s["full_snapshot_and_k3_equalities"] for s in receipt["scenarios"]
    )
    ratio_by_name={s["name"]:s["cold_batch_speedup"]
                   for s in receipt["scenarios"]}
    receipt["both_cohort_first_gain_factor"]=next(
        (factor for factor in FACTORS
         if ratio_by_name[f"sparse_x{factor}"]>=1.05
         and ratio_by_name[f"dense_x{factor}"]>=1.05),None
    )
    print("EXP034_RECEIPT_BEGIN="+json.dumps(receipt,sort_keys=True))
    for row in receipt["scenarios"]:
        print(f'{row["name"]}: {row["cold_batch_speedup"]:.3f}x')
    print("Both-cohort descriptive crossover:",
          receipt["both_cohort_first_gain_factor"])
    return 0


if __name__=="__main__":
    sys.exit(main())
