"""EXP039: cold end-to-end *feature-only* comparison without full token copies.

Inputs remain fictional and source-identified. One original line per seed
retains all raw paired timings and full exact nine-feature comparisons.
Usage: PYTHONHASHSEED=0|123 PYTHONPATH=src:. python .../benchmark.py
"""

import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.compact_context_views import (
    compile_compact_context_source, compare_compact_contexts,
)
from tokenizer_engine.context_document_index import compile_mention_source
from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.context_sets import (
    compile_context_sets, compare_compiled_contexts,
)
from tokenizer_engine.sense_router import ContextDocument

ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
ROUNDS=7
VOCAB2=("alfa","snöväg","fågel","🦊","himmel","söder","stjärna","grus")
SOURCES=(
    "src/tokenizer_engine/compact_context_views.py",
    "src/tokenizer_engine/context_features.py",
    "src/tokenizer_engine/context_sets.py",
    "src/tokenizer_engine/context_document_index.py",
    "src/tokenizer_engine/sense_router.py",
    "experiments/mention_source_index/benchmark.py",
    "experiments/compact_context_views/benchmark.py",
)


def canonical(obj):
    return json.dumps(
        obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),
        allow_nan=False,
    ).encode("utf-8")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def fixture():
    # Reuse the exact source generation of EXP037; change no historical file.
    path=ROOT/"experiments/mention_source_index/benchmark.py"
    spec=importlib.util.spec_from_file_location("_frozen_exp037",path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    a, selected_a=module.make_workload()
    clauses=tuple(
        f"{VOCAB2[i%len(VOCAB2)]} bilade fiktiv{i:04d} "
        f"{VOCAB2[(5*i+2)%len(VOCAB2)]}"
        for i in range(768)
    )
    b=ContextDocument.from_text(" . ".join(clauses)+".")
    selected_b=b.mentions("bilade")[::6]
    if len(selected_a)!=128 or len(selected_b)!=128:
        raise AssertionError("Wrong authored source cohort size")
    return (a,b), (selected_a,selected_b)


def pair_positions():
    return tuple((i%128,(i*7+3)%128) for i in range(256))


def compiled_original(docs, mentions, pairs):
    # Existing EXP037 + EXP032/036 best reusable feature path.
    indexes=tuple(compile_mention_source(d) for d in docs)
    datasets=tuple(
        tuple(compile_context_sets(index.prepare(m)) for m in choices)
        for index,choices in zip(indexes,mentions)
    )
    return tuple(
        compare_compiled_contexts(datasets[0][i],datasets[-1][j]).vector
        for i,j in pairs
    )


def compact_candidate(docs, mentions, pairs):
    indexes=tuple(
        compile_compact_context_source(compile_mention_source(d))
        for d in docs
    )
    datasets=tuple(
        tuple(index.prepare(m) for m in choices)
        for index,choices in zip(indexes,mentions)
    )
    return tuple(
        compare_compact_contexts(datasets[0][i],datasets[-1][j]).vector
        for i,j in pairs
    )


def single_original(docs,mentions,pairs):
    a=prepare_mention_context(docs[0],mentions[0][pairs[0][0]])
    b=prepare_mention_context(docs[0],mentions[0][pairs[0][1]])
    return (compare_prepared_contexts(a,b).vector,)


def single_compact(docs,mentions,pairs):
    source=compile_compact_context_source(compile_mention_source(docs[0]))
    a=source.prepare(mentions[0][pairs[0][0]])
    b=source.prepare(mentions[0][pairs[0][1]])
    return (compare_compact_contexts(a,b).vector,)


def core_affinity():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("CPU-affinity controls not available")
    available=sorted(os.sched_getaffinity(0))
    if len(available)<2:
        raise RuntimeError("Two affinity cores unavailable")
    cores=tuple(available[:2])
    os.sched_setaffinity(0,set(cores))
    if len(os.sched_getaffinity(0))!=2:
        raise RuntimeError("Cannot pin exactly two cores")
    return cores


def execute():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in SEEDS:
        raise RuntimeError("Frozen experiment needs hashseed=0 or 123")
    cores=core_affinity()
    docs,mentions=fixture()
    mixed_pairs=pair_positions()
    scenarios=(
        ("cold_same_256", (docs[0],), (mentions[0],), mixed_pairs,
         compiled_original,compact_candidate),
        ("cold_cross_256",docs,mentions,mixed_pairs,
         compiled_original,compact_candidate),
        ("cold_one", (docs[0],), (mentions[0],),
         ((0,1),),single_original,single_compact),
    )
    receipt={
        "study":"EXP039","protocol":1,
        "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
        "python":platform.python_version(),"hashseed":seed,
        "cpu_affinity":list(cores),
        "rounds":ROUNDS,"source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in SOURCES
        },
        "original_document_sha256":[d.sha256 for d in docs],
        "selected_mentions_sha256":digest([
            [(m.start,m.end,m.surface) for m in choices] for choices in mentions
        ]),
        "fixture_sha256":digest({
            "documents":[d.text for d in docs],
            "mentions":[[(m.start,m.end,m.surface) for m in t] for t in mentions],
        }),
        "scenarios":[],
    }
    for name,source,selected,pairs,baseline,candidate in scenarios:
        expected=baseline(source,selected,pairs)
        actual=candidate(source,selected,pairs)
        if expected!=actual:
            raise AssertionError(f"{name}: mismatched nine public features")
        if len(expected)!=len(pairs):
            raise AssertionError(f"{name}: missing pair outcomes")
        for _ in range(3):
            if baseline(source,selected,pairs)!=candidate(source,selected,pairs):
                raise AssertionError("Warmup had unequal feature vectors")
        raw={"baseline_ns":[],"compact_ns":[]}
        enabled=gc.isenabled()
        gc.disable()
        try:
            for i in range(ROUNDS):
                arms=(("baseline_ns",baseline),("compact_ns",candidate))
                if i%2:
                    arms=arms[::-1]
                for label,fn in arms:
                    start=time.perf_counter_ns()
                    result=fn(source,selected,pairs)
                    raw[label].append(time.perf_counter_ns()-start)
                    if result!=expected:
                        raise AssertionError(f"{name}: timed feature drift")
        finally:
            if enabled:
                gc.enable()
        median={k:statistics.median(v) for k,v in raw.items()}
        receipt["scenarios"].append({
            "name":name,
            "source_documents":len(source),
            "mentions_per_document":[len(s) for s in selected],
            "pair_count":len(pairs),
            "exact_nine_feature_equalities":len(pairs),
            "feature_sha256":digest(expected),
            "raw_ns":raw,"median_ns":median,
            "baseline_over_compact":
                median["baseline_ns"]/median["compact_ns"],
        })
    receipt["all_raw_timing_samples"]=sum(
        sum(len(vals) for vals in row["raw_ns"].values())
        for row in receipt["scenarios"]
    )
    receipt["all_exact_nine_feature_pairs"]=sum(
        row["exact_nine_feature_equalities"] for row in receipt["scenarios"]
    )
    receipt["passes_frozen_cold_batch_gate"]=all(
        row["baseline_over_compact"]>=1.05
        for row in receipt["scenarios"] if row["name"]!="cold_one"
    )
    receipt["raw_timing_sha256"]=digest({
        r["name"]:r["raw_ns"] for r in receipt["scenarios"]
    })
    return receipt


if __name__=="__main__":
    data=execute()
    print("EXP039_RECEIPT_JSON="+canonical(data).decode("utf-8"),flush=True)
    for row in data["scenarios"]:
        print(f'{row["name"]}: {row["baseline_over_compact"]:.4f}x')
    print("Frozen batch gate passed:",data["passes_frozen_cold_batch_gate"])
