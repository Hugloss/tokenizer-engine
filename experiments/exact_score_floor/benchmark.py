"""EXP044 frozen two-core incremental full-compiler ordered/score-floor timing.

Reuses exact EXP034 published authored inputs, not EXP039's performance
claims. A raw observation is never replaced or overwritten.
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
from unittest.mock import patch

from experiments.stable_score_reuse.benchmark import cohorts, freeze_hash
from tokenizer_engine import stable_compound_rank as module


SEED=44044
ROUNDS=9
NAMES=("sparse_mixed","dense_repeated","distinct_negative")
MODES=("ordered","ordered_score_floor")


def source_digests():
    from experiments.stable_score_reuse import benchmark as fixed
    return {
        "benchmark_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "fixture_source_sha256":hashlib.sha256(Path(fixed.__file__).read_bytes()).hexdigest(),
    }


def compile_batch(model,words,mode):
    start=time.perf_counter_ns()
    rows=tuple(module.compile_stable_compound_rank(
        model,word,beam_strategy=mode,max_k=16,reuse_atomic_scores=False
    ) for word in words)
    return time.perf_counter_ns()-start,rows


def key_calls(model,word,mode):
    with patch.object(module,"_rank_key",wraps=module._rank_key) as spy:
        row=module.compile_stable_compound_rank(
            model,word,beam_strategy=mode,max_k=16
        )
        return spy.call_count,row


def original_pair_sha(name,index,order,ordered_ns,floor_ns):
    text=(f"EXP044|{name}|{index}|{','.join(order)}|"
          f"{ordered_ns}|{floor_ns}\n")
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def run(source_commit):
    if os.environ.get("PYTHONHASHSEED")!="0":
        raise RuntimeError("EXP044 requires PYTHONHASHSEED=0")
    available=sorted(os.sched_getaffinity(0))
    if len(available)<2:
        raise RuntimeError("exactly two CPU cores required")
    cpus=[0,1] if 0 in available and 1 in available else available[:2]
    os.sched_setaffinity(0,cpus)
    if sorted(os.sched_getaffinity(0))!=cpus:
        raise RuntimeError("two-core affinity not established")
    receipt={
        "experiment":"EXP044","source_commit":source_commit,
        "rounds":ROUNDS,"seed":SEED,"hashseed":"0","cpu_affinity":cpus,
        "python":platform.python_version(),"platform":platform.platform(),
        "source":source_digests(),"arms":[]
    }
    groups=cohorts()
    if tuple(x[0] for x in groups)!=NAMES:
        raise AssertionError("frozen EXP034 cohort identities changed")
    for name,model,words,lexicon in groups:
        if len(words)!=64:
            raise AssertionError("frozen sample count changed")
        _,prepared_ordered=compile_batch(model,words,"ordered")
        _,prepared_floor=compile_batch(model,words,"ordered_score_floor")
        if prepared_ordered!=prepared_floor:
            raise AssertionError("initial full public exact equality failed: "+name)
        # Untimed cross-check with EXP034 atomic reuse enabled for all words.
        for word in words:
            a=module.compile_stable_compound_rank(
                model,word,beam_strategy="ordered",reuse_atomic_scores=True)
            b=module.compile_stable_compound_rank(
                model,word,beam_strategy="ordered_score_floor",
                reuse_atomic_scores=True)
            if a!=b:
                raise AssertionError("EXP034 exact reuse parity failed: "+name)
        count_a,row_a=key_calls(model,words[0],"ordered")
        count_b,row_b=key_calls(model,words[0],"ordered_score_floor")
        if row_a!=row_b:
            raise AssertionError("key callback changed output: "+name)
        paired=[]
        for i in range(ROUNDS):
            order=MODES if i%2==0 else MODES[::-1]
            elapsed={}
            rows={}
            for mode in order:
                gc.collect()
                elapsed[mode],rows[mode]=compile_batch(model,words,mode)
            if rows["ordered"]!=rows["ordered_score_floor"]:
                raise AssertionError("timed exact result mismatch: "+name)
            if rows["ordered"]!=prepared_ordered:
                raise AssertionError("nonrepeatable original source: "+name)
            reference_ns=elapsed["ordered"]
            floor_ns=elapsed["ordered_score_floor"]
            paired.append({
                "iteration":i,"order":list(order),
                "ordered_ns":reference_ns,"floor_ns":floor_ns,
                "pair_sha256":original_pair_sha(
                    name,i,order,reference_ns,floor_ns),
            })
        median_reference=statistics.median(x["ordered_ns"] for x in paired)
        median_floor=statistics.median(x["floor_ns"] for x in paired)
        receipt["arms"].append({
            "name":name,"words":len(words),"lexicon_size":len(lexicon),
            "fixture_sha256":freeze_hash(lexicon,words),
            "source_edges":sum(x.source_edge_count for x in prepared_ordered),
            "examined_updates":sum(x.examined_updates for x in prepared_ordered),
            "atomic_evaluations":sum(
                x.atomic_score_evaluations for x in prepared_ordered),
            "representative_key_calls":{
                "ordered":count_a,"ordered_score_floor":count_b,
            },
            "all_full_public_results_equal":True,
            "raw_pairs":paired,
            "median_ordered_ns":median_reference,
            "median_floor_ns":median_floor,
            "incremental_speedup":median_reference/median_floor,
        })
    return receipt


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():
        parser.error("refuse to overwrite the original receipt")
    payload=run(args.source_commit)
    output=json.dumps(payload,indent=2,sort_keys=True)+"\n"
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(output,encoding="utf-8")
    print("EXP044_ORIGINAL_SHA256",hashlib.sha256(output.encode("utf-8")).hexdigest())
    print("EXP044_ORIGINAL_JSON_START")
    print(output,end="")
    print("EXP044_ORIGINAL_JSON_END")
    for arm in payload["arms"]:
        print(arm["name"],"ratio",round(arm["incremental_speedup"],4),
              "key calls",arm["representative_key_calls"])


if __name__=="__main__":
    main()
