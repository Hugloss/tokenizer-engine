"""EXP038 full source construction: legacy vs validated raw-byte reuse.

Run: PYTHONHASHSEED=0|123 PYTHONPATH=src:. python experiments/utf8_offset_reuse/benchmark.py
No external datasets, pretrained model, or source rights ambiguity.
"""
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.sense_router import ContextDocument
from experiments.utf8_offset_reuse.candidate import (
    from_valid_utf8_leads, from_single_validation
)

ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
ROUNDS=9


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def fixed_cases():
    return {
        "ascii":(
            "the small horse travels down the road and stays near the barn. "
            "alpha beta gamma delta theta omega zeta. "
        )*260,
        "swedish":(
            "Åsa bilade ner till Europa och återvände till källargolvet. "
            "snövägen järnvägsstationen höghastighetståg svenskföretagen. "
        )*190,
        "multibyte":(
            "🐎🙂🚀🏇️東京 電車 猫犬 русский кошка 東京 🐎\x00. "
            "собака Москва 車🚀 и снова 🐎. "
        )*220,
        "mixed":(
            "Straße STRASSE straße Åsa snö bilade källargolvet. "
            "🐎\x00東京 a\u0308 e\u0301 vågskvalp BILADE genom Europa! "
        )*230,
    }


def pin_two():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("two-CPU affinity unavailable")
    cpus=sorted(os.sched_getaffinity(0))
    if len(cpus)<2:
        raise RuntimeError("fewer than two available CPUs")
    chosen=tuple(cpus[:2])
    os.sched_setaffinity(0,set(chosen))
    if set(os.sched_getaffinity(0))!=set(chosen):
        raise RuntimeError("could not pin two cores")
    return chosen


def source_record(doc):
    return {
        "sha256":doc.sha256,
        "words":[(w.start,w.end,w.surface) for w in doc.words],
        "byte_offsets":doc.byte_offsets,
        "word_start_index":sorted(doc.word_start_index.items()),
        "surface_index":sorted((
            key,[(w.start,w.end,w.surface) for w in value]
        ) for key,value in doc.surface_index.items()),
    }


def parity(text):
    legacy=ContextDocument.from_text(text)
    lead=from_valid_utf8_leads(text)
    single=from_single_validation(text)
    a,b,c=source_record(legacy),source_record(lead),source_record(single)
    if a!=b or b!=c:
        raise AssertionError("document source or derived offset/index parity")
    offsets=legacy.byte_offsets
    if len(offsets)!=len(text)+1 or offsets[0]!=0:
        raise AssertionError("incorrect coordinate length")
    # Independent reference, paid only in preflight: every Unicode codepoint
    # boundary is the full UTF-8 encoded prefix length.
    offset=0
    for i,char in enumerate(text):
        if offsets[i] != offset:
            raise AssertionError(f"source UTF-8 byte mismatch at {i}")
        offset+=len(char.encode("utf-8"))
    if offsets[-1]!=offset:
        raise AssertionError("final UTF-8 endpoint mismatch")
    return len(text),len(legacy.words),sha(a)


def paired_three(arms):
    names=("legacy","lead","single")
    for _ in range(3):
        values=[arms[name]() for name in names]
        if values[0]!=values[1] or values[0]!=values[2]:
            raise AssertionError("arm checksum differs")
    originals={key:[] for key in names}
    was_gc=gc.isenabled()
    gc.disable()
    try:
        for i in range(ROUNDS):
            order=names[i%3:]+names[:i%3]
            for name in order:
                begin=time.perf_counter_ns()
                got=arms[name]()
                originals[name].append(time.perf_counter_ns()-begin)
                if got!=values[0]:
                    raise AssertionError("timed output differs")
    finally:
        if was_gc:
            gc.enable()
    median={name:statistics.median(originals[name]) for name in names}
    return {
        "raw_ns":originals, "median_ns":median,
        "legacy_over_lead":median["legacy"]/median["lead"],
        "legacy_over_single":median["legacy"]/median["single"],
        "lead_over_single":median["lead"]/median["single"],
    }


def execute():
    cpus=pin_two()
    hashseed=os.environ.get("PYTHONHASHSEED")
    if hashseed not in SEEDS:
        raise RuntimeError("frozen hash seeds required: 0 or 123")
    cases=fixed_cases()
    references={}
    for name,text in cases.items():
        count,words,digest=parity(text)
        references[name]={
            "text_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "codepoints":count,
            "word_count":words,
            "document_digest":digest,
        }
    runs={}
    for name,text in cases.items():
        def legacy():
            d=ContextDocument.from_text(text)
            return (d.sha256,len(d.words),len(d.byte_offsets),
                    len(d.surface_index))
        def lead():
            d=from_valid_utf8_leads(text)
            return (d.sha256,len(d.words),len(d.byte_offsets),
                    len(d.surface_index))
        def single():
            d=from_single_validation(text)
            return (d.sha256,len(d.words),len(d.byte_offsets),
                    len(d.surface_index))
        runs[name]=paired_three({"legacy":legacy,"lead":lead,"single":single})
    paths=(
        "experiments/utf8_offset_reuse/candidate.py",
        "experiments/utf8_offset_reuse/benchmark.py",
        "src/tokenizer_engine/sense_router.py",
        "src/tokenizer_engine/sense_fusion.py",
    )
    receipt={
        "study":"EXP038","protocol":1,
        "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
        "python":platform.python_version(),
        "hashseed":hashseed,"cpus":list(cpus),
        "sources_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in paths
        },
        "fixture_sha256":sha(cases),
        "cases":references,
        "runs":runs,
    }
    receipt["raw_timing_sha256"]=sha({
        name:row["raw_ns"] for name,row in runs.items()
    })
    return receipt


if __name__=="__main__":
    print("EXP038_RECEIPT_JSON="+canonical(execute()).decode("utf-8"),
          flush=True)
