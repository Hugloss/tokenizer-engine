"""EXP045 frozen paired cross-document full-feature comparison benchmark.

Run: PYTHONHASHSEED=0|123 PYTHONPATH=src:. python experiments/compact_source_pair/benchmark.py
No external datasets, pretrained models, user content or file downloads.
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


ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
ROUND_COUNT=9
CLAUSE_COUNT=768
MENTION_COUNT=128
PAIR_COUNT=256
CONSUMERS=4


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def pin_two_cpus():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("two-CPU affinity unavailable")
    permitted=sorted(os.sched_getaffinity(0))
    if len(permitted)<2:
        raise RuntimeError("fewer than two allowed CPUs")
    cpus=tuple(permitted[:2])
    os.sched_setaffinity(0,set(cpus))
    if set(os.sched_getaffinity(0))!=set(cpus):
        raise RuntimeError("could not pin exactly two cores")
    return cpus


def fixture():
    # 768 common unique lexeme types and another 768 unique to each
    # source force a nontrivial, repeatedly expensive document intersection.
    texta=" ".join(
        f"Åsa bilade uniktA{i:04d} gemensam{i:04d} väg."
        for i in range(CLAUSE_COUNT)
    )
    textb=" ".join(
        f"🐎 bilade uniktB{i:04d} gemensam{i:04d} skog."
        for i in range(CLAUSE_COUNT)
    )
    a=ContextDocument.from_text(texta)
    b=ContextDocument.from_text(textb)
    left=tuple(x for item in zip(
        a.mentions("bilade")[::12],
        (a.mentions(f"uniktA{i:04d}")[0] for i in range(0,CLAUSE_COUNT,12))
    ) for x in item)
    right=tuple(x for item in zip(
        b.mentions("bilade")[::12],
        (b.mentions(f"uniktB{i:04d}")[0] for i in range(0,CLAUSE_COUNT,12))
    ) for x in item)
    pairs=tuple((i%MENTION_COUNT,(17*i+11)%MENTION_COUNT)
                for i in range(PAIR_COUNT))
    if len(left)!=MENTION_COUNT or len(right)!=MENTION_COUNT or len(pairs)!=PAIR_COUNT:
        raise AssertionError("frozen original cohort changed")
    return a,b,left,right,pairs


def exact_parity(a,b,left,right,pairs,ca,cb,compiled):
    la=tuple(ca.prepare(m) for m in left)
    rb=tuple(cb.prepare(m) for m in right)
    original_a=tuple(prepare_mention_context(a,m) for m in left)
    original_b=tuple(prepare_mention_context(b,m) for m in right)
    for i,sp in enumerate(left):
        if (la[i].materialize_prepared()!=original_a[i]
                or original_a[i].byte_start!=
                    len(a.text[:sp.start].encode("utf-8"))):
            raise AssertionError(f"left original source mismatch at {i}")
    for i,sp in enumerate(right):
        if (rb[i].materialize_prepared()!=original_b[i]
                or original_b[i].byte_start!=
                    len(b.text[:sp.start].encode("utf-8"))):
            raise AssertionError(f"right original source mismatch at {i}")
    records=[]
    nonunit=0
    for i,j in pairs:
        for x,y in ((i,j),(j,i)):
            legacy=compare_prepared_contexts(original_a[x],original_b[y])
            direct=compare_compact_contexts(la[x],rb[y])
            candidate=compiled.compare(la[x],rb[y])
            backwards=compiled.compare(rb[y],la[x])
            if not legacy==direct==candidate==backwards:
                raise AssertionError(f"nine-vector mismatch at {x},{y}")
            if legacy.whole_jaccard < 1:
                nonunit+=1
            records.append((x,y,*legacy.vector))
    if len(records)!=512 or nonunit==0:
        raise AssertionError("invalid original cross-document parity cohort")
    if len(compiled.common_vocabulary)<CLAUSE_COUNT:
        raise AssertionError("cross-document common vocabulary too small")
    return la,rb,{
        "parity_vectors":len(records),
        "nonunit_whole_jaccard":nonunit,
        "parity_sha256":sha(records),
        "common_type_count":compiled.common_type_count,
        "left_missing_total":sum(len(x.missing_full_types) for x in la),
        "right_missing_total":sum(len(x.missing_full_types) for x in rb),
    }


def paired(direct,compiled):
    expected=direct()
    for _ in range(3):
        if direct()!=expected or compiled()!=expected:
            raise AssertionError("paired arms differ in complete vector checksum")
    raw={"direct":[],"paired":[]}
    was_gc=gc.isenabled()
    gc.disable()
    try:
        for round_i in range(ROUND_COUNT):
            arms=(("direct",direct),("paired",compiled))
            if round_i%2:
                arms=arms[::-1]
            for name,fn in arms:
                started=time.perf_counter_ns()
                got=fn()
                raw[name].append(time.perf_counter_ns()-started)
                if got!=expected:
                    raise AssertionError("timed complete feature checksum changed")
    finally:
        if was_gc:
            gc.enable()
    median={name:statistics.median(values) for name,values in raw.items()}
    return {"raw_ns":raw,"median_ns":median,
            "direct_over_paired":median["direct"]/median["paired"]}


def execute():
    cpus=pin_two_cpus()
    hashseed=os.environ.get("PYTHONHASHSEED")
    if hashseed not in SEEDS:
        raise RuntimeError("frozen hash seeds must be 0 or 123")
    a,b,left,right,pairs=fixture()
    ca,cb=compile_compact_context_source(a),compile_compact_context_source(b)
    compiled=compile_compact_source_pair(ca,cb)
    la,rb,parity=exact_parity(a,b,left,right,pairs,ca,cb,compiled)

    def direct_four():
        return sum(
            sum(compare_compact_contexts(la[i],rb[j]).vector)
            for _ in range(CONSUMERS) for i,j in pairs
        )

    def paired_four(pair):
        return sum(
            sum(pair.compare(la[i],rb[j]).vector)
            for _ in range(CONSUMERS) for i,j in pairs
        )

    def cold_four():
        pair=compile_compact_source_pair(ca,cb)
        return paired_four(pair)

    first_left,first_right=la[1],rb[1]

    def direct_one():
        return sum(compare_compact_contexts(first_left,first_right).vector)

    def paired_one():
        pair=compile_compact_source_pair(ca,cb)
        return sum(pair.compare(first_left,first_right).vector)

    runs={
        "warm_four":paired(direct_four,lambda:paired_four(compiled)),
        "cold_four":paired(direct_four,cold_four),
        "cold_one":paired(direct_one,paired_one),
    }
    paths=(
        "experiments/compact_source_pair/benchmark.py",
        "src/tokenizer_engine/compact_source_pair.py",
        "src/tokenizer_engine/compact_context.py",
        "src/tokenizer_engine/context_document_index.py",
    )
    receipt={
        "study":"EXP045","protocol":1,
        "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
        "python":platform.python_version(),"hashseed":hashseed,
        "cpus":list(cpus),"clauses":CLAUSE_COUNT,
        "left_words":len(a.words),"right_words":len(b.words),
        "left_vocab":len(ca.vocabulary),"right_vocab":len(cb.vocabulary),
        "left_source_sha256":a.sha256,"right_source_sha256":b.sha256,
        "fixture_sha256":sha({
            "texta":a.text,"textb":b.text,
            "left_mentions":[(m.start,m.end,m.surface) for m in left],
            "right_mentions":[(m.start,m.end,m.surface) for m in right],
            "pairs":pairs,
        }),
        "files_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in paths
        },
        "mentions_per_document":len(left),"pairs":len(pairs),
        "consumers":CONSUMERS,
        **parity,
        "runs":runs,
    }
    receipt["raw_timing_sha256"]=sha({
        name:row["raw_ns"] for name,row in runs.items()
    })
    return receipt


if __name__=="__main__":
    print("EXP045_RECEIPT_JSON="+canonical(execute()).decode("utf-8"),
          flush=True)
