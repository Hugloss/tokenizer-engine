"""EXP037 exact one-scan indexed context preparation, two-core paired benchmark.

Run: PYTHONHASHSEED=0|123 PYTHONPATH=src:. python experiments/mention_source_index/benchmark.py
No external datasets, pretrained model, or private source material.
"""
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.context_features import prepare_mention_context
from tokenizer_engine.context_document_index import compile_mention_source
from tokenizer_engine.sense_router import ContextDocument


ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
ROUNDS=9
VOCAB=("Åsa","snö","träd","🐎","väg","bok","stål","skog")
CLAUSES=768
MENTIONS=128


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def two_cpus():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("CPU-affinity control missing")
    available=sorted(os.sched_getaffinity(0))
    if len(available)<2:
        raise RuntimeError("fewer than two available CPUs")
    cpus=tuple(available[:2])
    os.sched_setaffinity(0,set(cpus))
    if len(os.sched_getaffinity(0))!=2:
        raise RuntimeError("could not pin two cores")
    return cpus


def make_workload():
    clauses=tuple(f"{VOCAB[i%len(VOCAB)]} bilade {VOCAB[(3*i+1)%len(VOCAB)]}"
                  for i in range(CLAUSES))
    text=" . ".join(clauses)+"."
    doc=ContextDocument.from_text(text)
    found=doc.mentions("bilade")
    if len(found)!=CLAUSES:
        raise AssertionError("fixture lost focus mentions")
    selected=found[::6]
    if len(selected)!=MENTIONS:
        raise AssertionError("fixture selected wrong number of mentions")
    return doc,selected


def exact_parity(doc,mentions,idx):
    full=[]
    for mention in mentions:
        baseline=prepare_mention_context(doc,mention)
        candidate=idx.prepare(mention)
        if baseline!=candidate:
            raise AssertionError(f"source mismatch for mention {mention}")
        if baseline.byte_start!=len(doc.text[:mention.start].encode("utf-8")):
            raise AssertionError("mismatch at original UTF-8 start")
        if baseline.byte_end!=len(doc.text[:mention.end].encode("utf-8")):
            raise AssertionError("mismatch at original UTF-8 end")
        full.append((baseline.start, baseline.end,
                     baseline.byte_start,baseline.byte_end,
                     baseline.full_tokens,baseline.window_tokens,
                     baseline.local_bigrams,baseline.local_char_trigrams,
                     baseline.left_neighbor,baseline.right_neighbor,
                     baseline.relative_focus_position))
    return len(full),sha(full)


def pair(first,second):
    raw={"direct":[],"indexed":[]}
    for _ in range(3):
        if first()!=second():
            raise AssertionError("unequal checksum in paired arms")
    was_gc=gc.isenabled()
    gc.disable()
    try:
        for i in range(ROUNDS):
            order=(("direct",first),("indexed",second))
            if i%2:
                order=order[::-1]
            for name,fn in order:
                begin=time.perf_counter_ns()
                got=fn()
                raw[name].append(time.perf_counter_ns()-begin)
                if got!=expected_checksum:
                    raise AssertionError("timed result checksum changed")
    finally:
        if was_gc:
            gc.enable()
    medians={k:statistics.median(v) for k,v in raw.items()}
    return {"raw_ns":raw, "median_ns":medians,
            "direct_over_indexed":medians["direct"]/medians["indexed"]}


def execute():
    cpus=two_cpus()
    hashseed=os.environ.get("PYTHONHASHSEED")
    if hashseed not in SEEDS:
        raise RuntimeError("frozen hash seeds 0/123 required")
    doc,mentions=make_workload()
    index=compile_mention_source(doc)
    checks,reference_digest=exact_parity(doc,mentions,index)
    if checks!=MENTIONS or len(index.word_starts)!=len(doc.words):
        raise AssertionError("indexed source fixture changed")

    def checksum(prepared):
        # Checksum is constant-size but forces the COMPLETE output tuple
        # materialization and its correct exact source endpoints.
        return sum(len(x.full_tokens)+x.byte_start+x.byte_end+
                   len(x.window_tokens)+len(x.local_char_trigrams)
                   for x in prepared)

    def direct_all():
        return checksum(prepare_mention_context(doc,m) for m in mentions)

    def indexed_warm():
        return checksum(index.prepare(m) for m in mentions)

    def indexed_cold():
        ix=compile_mention_source(doc)
        return checksum(ix.prepare(m) for m in mentions)

    first=mentions[0]

    def direct_single():
        return checksum([prepare_mention_context(doc,first)])

    def indexed_single():
        ix=compile_mention_source(doc)
        return checksum([ix.prepare(first)])

    global expected_checksum
    expected_checksum=direct_all()
    runs={
        "warm_many":pair(direct_all,indexed_warm),
        "cold_many":pair(direct_all,indexed_cold),
    }
    expected_checksum=direct_single()
    runs["cold_one"]=pair(direct_single,indexed_single)

    paths=(
        "src/tokenizer_engine/context_document_index.py",
        "src/tokenizer_engine/context_features.py",
        "src/tokenizer_engine/sense_router.py",
        "experiments/mention_source_index/benchmark.py",
    )
    receipt={
        "study":"EXP037","protocol":1,
        "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
        "python":platform.python_version(),
        "hashseed":hashseed,"cpus":list(cpus),
        "clauses":CLAUSES,"mentions":MENTIONS,
        "words":len(doc.words),"context_sha256":doc.sha256,
        "fixture_sha256":sha({
            "text":doc.text,
            "mention_spans":[(m.start,m.end,m.surface) for m in mentions],
        }),
        "source_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in paths
        },
        "parity_checks":checks,"parity_sha256":reference_digest,
        "runs":runs,
    }
    receipt["raw_timing_sha256"]=sha({
        name:arm["raw_ns"] for name,arm in runs.items()
    })
    return receipt


if __name__=="__main__":
    print("EXP037_RECEIPT_JSON="+canonical(execute()).decode("utf-8"),
          flush=True)
