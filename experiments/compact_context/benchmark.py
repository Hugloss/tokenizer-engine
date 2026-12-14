"""EXP039 strict two-core A/B paired benchmark for compact context evidence.

Run:
  PYTHONHASHSEED=0|123 PYTHONPATH=src:. python experiments/compact_context/benchmark.py

Only original constructed fiction; no publisher data, model or external deps.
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
    compile_compact_context_from_index,
    compile_compact_context_source,
    compare_compact_contexts,
)
from tokenizer_engine.context_document_index import compile_mention_source
from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.context_sets import (
    compare_compiled_contexts, compile_context_sets,
)
from tokenizer_engine.sense_router import ContextDocument


ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
ROUND_COUNT=9
CLAUSE_COUNT=768
MENTION_COUNT=128
PAIR_COUNT=256
VOCAB=("Åsa","snö","träd","🐎","väg","bok","Straße","skog")


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False).encode("utf-8")


def sha(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def pin_two_cores():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("two-CPU affinity unavailable")
    permitted=sorted(os.sched_getaffinity(0))
    if len(permitted)<2:
        raise RuntimeError("two CPU cores not available")
    cpus=tuple(permitted[:2])
    os.sched_setaffinity(0,set(cpus))
    if set(os.sched_getaffinity(0))!=set(cpus):
        raise RuntimeError("failed strict two-CPU affinity")
    return cpus


def fixture():
    # 768 unique focus candidates are necessary to test removal of lexemes
    # that appear only once; 768 frequent 'bilade' provide a repeated control.
    clauses=tuple(
        f"{VOCAB[i%len(VOCAB)]} bilade unikt{i:04d} "
        f"{VOCAB[(3*i+1)%len(VOCAB)]}."
        for i in range(CLAUSE_COUNT)
    )
    text=" ".join(clauses)
    doc=ContextDocument.from_text(text)
    common=doc.mentions("bilade")[::12]
    unique=tuple(doc.mentions(f"unikt{i:04d}")[0]
                 for i in range(0,CLAUSE_COUNT,12))
    mentions=tuple(span for two in zip(common,unique) for span in two)
    pairs=tuple((i%MENTION_COUNT,(17*i+11)%MENTION_COUNT)
                for i in range(PAIR_COUNT))
    if len(mentions)!=MENTION_COUNT or len(pairs)!=PAIR_COUNT:
        raise AssertionError("frozen batch fixture dimensions changed")
    return doc,mentions,pairs


def reference_parity(doc,mentions,pairs,index,compact):
    old=tuple(index.prepare(m) for m in mentions)
    simple=tuple(prepare_mention_context(doc,m) for m in mentions)
    small=tuple(compact.prepare(m) for m in mentions)
    compiled=tuple(compile_context_sets(p) for p in old)
    for i,(a,b,c) in enumerate(zip(old,simple,small)):
        if a!=b or c.materialize_prepared()!=a:
            raise AssertionError(f"source evidence mismatch at mention {i}")
        if c.full_token_set!=frozenset(a.full_tokens):
            raise AssertionError(f"missing-type source-count mismatch at {i}")
        m=mentions[i]
        if (a.byte_start!=len(doc.text[:m.start].encode("utf-8"))
                or a.byte_end!=len(doc.text[:m.end].encode("utf-8"))):
            raise AssertionError("byte-coordinate boundary mismatch")
    records=[]
    nonunit=0
    for i,j in pairs:
        for a,b in ((i,j),(j,i)):
            legacy=compare_prepared_contexts(simple[a],simple[b])
            baseline=compare_compiled_contexts(compiled[a],compiled[b])
            new=compare_compact_contexts(small[a],small[b])
            if not (legacy==baseline==new):
                raise AssertionError(f"full nine-feature parity failed at {a}, {b}")
            if legacy.whole_jaccard < 1:
                nonunit+=1
            records.append((a,b,*new.vector))
    if len(records)!=512 or nonunit==0:
        raise AssertionError("insufficient true-negative whole-jaccard controls")
    return {"parity_vectors":len(records), "nonunit_whole_jaccard":nonunit,
            "parity_sha256":sha(records),
            "missing_types_total":sum(len(x.missing_full_types) for x in small)}


def paired(first,second):
    for _ in range(3):
        if first()!=second():
            raise AssertionError("nine-feature checksums differ")
    originals={"full":[],"compact":[]}
    was_gc=gc.isenabled()
    gc.disable()
    try:
        for round_i in range(ROUND_COUNT):
            arms=(("full",first),("compact",second))
            if round_i%2:
                arms=arms[::-1]
            for name,fn in arms:
                start=time.perf_counter_ns()
                got=fn()
                originals[name].append(time.perf_counter_ns()-start)
                if got!=expected_checksum:
                    raise AssertionError("timed nine-feature checksum changed")
    finally:
        if was_gc:
            gc.enable()
    median={name:statistics.median(originals[name]) for name in originals}
    return {
        "raw_ns":originals,
        "median_ns":median,
        "full_over_compact":median["full"]/median["compact"],
    }


def execute():
    cpus=pin_two_cores()
    hashseed=os.environ.get("PYTHONHASHSEED")
    if hashseed not in SEEDS:
        raise RuntimeError("frozen PYTHONHASHSEED 0 or 123 required")
    doc,mentions,pairs=fixture()
    index=compile_mention_source(doc)
    compact=compile_compact_context_from_index(index)
    parity=reference_parity(doc,mentions,pairs,index,compact)

    def full_results(current_index,selected):
        contexts=tuple(compile_context_sets(current_index.prepare(m))
                       for m in selected)
        return sum(
            sum(compare_compiled_contexts(contexts[i],contexts[j]).vector)
            for i,j in pairs
        )

    def compact_results(current_source,selected):
        contexts=tuple(current_source.prepare(m) for m in selected)
        return sum(
            sum(compare_compact_contexts(contexts[i],contexts[j]).vector)
            for i,j in pairs
        )

    # Keep one-off work truly one pair (one explicitly unique focused word).
    only=mentions[1]
    def full_one():
        ix=compile_mention_source(doc)
        ctx=compile_context_sets(ix.prepare(only))
        return sum(compare_compiled_contexts(ctx,ctx).vector)

    def compact_one():
        source=compile_compact_context_source(doc)
        ctx=source.prepare(only)
        return sum(compare_compact_contexts(ctx,ctx).vector)

    def full_warm():
        return full_results(index,mentions)

    def compact_warm():
        return compact_results(compact,mentions)

    def full_cold():
        return full_results(compile_mention_source(doc),mentions)

    def compact_cold():
        return compact_results(compile_compact_context_source(doc),mentions)

    global expected_checksum
    expected_checksum=full_warm()
    runs={
        "warm_many":paired(full_warm,compact_warm),
        "cold_many":paired(full_cold,compact_cold),
    }
    expected_checksum=full_one()
    runs["cold_one"]=paired(full_one,compact_one)

    paths=(
        "experiments/compact_context/benchmark.py",
        "src/tokenizer_engine/compact_context.py",
        "src/tokenizer_engine/context_document_index.py",
        "src/tokenizer_engine/context_sets.py",
        "src/tokenizer_engine/context_features.py",
    )
    receipt={
        "study":"EXP039","protocol":1,
        "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
        "python":platform.python_version(),"hashseed":hashseed,
        "cpus":list(cpus),"word_count":index.word_count,
        "unique_vocabulary_count":len(compact.vocabulary),
        "mentions":len(mentions),"pairs":len(pairs),
        "source_sha256":doc.sha256,
        "fixture_sha256":sha({
            "text":doc.text,
            "mentions":tuple((m.start,m.end,m.surface) for m in mentions),
            "pairs":pairs,
        }),
        "files_sha256":{
            path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
            for path in paths
        },
        **parity,
        "runs":runs,
    }
    receipt["raw_timing_sha256"]=sha({
        name:row["raw_ns"] for name,row in runs.items()
    })
    return receipt


if __name__=="__main__":
    print("EXP039_RECEIPT_JSON="+canonical(execute()).decode("utf-8"),
          flush=True)
