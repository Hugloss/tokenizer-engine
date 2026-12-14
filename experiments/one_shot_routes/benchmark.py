"""EXP025: real-codec cost of direct shallow routing versus eager top-16 snapshots.

No new production algorithm or model. The pretrained-model, real Swedish
morphology and causal LM questions are explicitly outside this experiment.
"""
from argparse import ArgumentParser
from collections import Counter
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
import sentencepiece as spm

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_routing import route_word, route_decision
from tokenizer_engine.compound_snapshot import prepare_compound

SOURCE = ROOT/"experiments/competitive_codec_routes/benchmark.py"
spec=importlib.util.spec_from_file_location("exp024_source",SOURCE)
previous=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(previous)

GRID=(("bpe",512,"raw"),("bpe",512,"hybrid"),
      ("unigram",512,"raw"),("unigram",512,"hybrid"))
ARMS=("codec_only","direct_k1","direct_k3","snapshot16_k1","snapshot16_k3")
TRIALS=9
SOURCES=(
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/compound_snapshot.py",
    "experiments/compound_lattice/fixture.py",
    "experiments/marker_free_compounds/benchmark.py",
    "experiments/hybrid_compounds/benchmark.py",
    "experiments/compiled_route_depths/benchmark.py",
    "experiments/competitive_codec_routes/benchmark.py",
    "experiments/one_shot_routes/benchmark.py",
)


def route_one(word, splitter, processor, arm):
    """Use public one-shot or prepared-snapshot route, never both in one arm."""
    encode=lambda surface: processor.encode(surface,out_type=int)
    decode=lambda ids: processor.decode(ids)
    if arm=="direct_k1":
        return route_word(word,splitter,encode,decode,top_k=1)
    if arm=="direct_k3":
        return route_word(word,splitter,encode,decode,top_k=3)
    if arm in ("snapshot16_k1","snapshot16_k3"):
        snapshot=prepare_compound(splitter,word)
        depth=1 if arm=="snapshot16_k1" else 3
        return route_decision(snapshot.decision_top_k(depth),encode,decode)
    raise ValueError("unrecognized routed arm")


def input_records(rows,splitter,processor):
    records=[]
    signatures=hashlib.sha256()
    for row in rows:
        word=row.word
        original=word.encode("utf-8")
        whole_ids=tuple(processor.encode(word,out_type=int))
        if processor.decode(list(whole_ids)).encode("utf-8")!=original:
            raise AssertionError("ordinary SentencePiece lost original bytes")
        routes={arm:route_one(word,splitter,processor,arm)
                for arm in ARMS if arm!="codec_only"}
        for route in routes.values():
            if processor.decode(list(route.ids)).encode("utf-8")!=original:
                raise AssertionError("routed byte reconstruction failed")
        parity1=routes["direct_k1"]==routes["snapshot16_k1"]
        parity3=routes["direct_k3"]==routes["snapshot16_k3"]
        for key in ("direct_k1","direct_k3","snapshot16_k1","snapshot16_k3"):
            signatures.update(repr((row.source_id,key,routes[key])).encode("utf-8"))
            signatures.update(b"\n")
        item={
            "source_id":row.source_id,"word":word,
            "group":row.group,"n_bytes":len(original),
            "whole":len(whole_ids),
            "direct_k1":len(routes["direct_k1"].ids),
            "direct_k3":len(routes["direct_k3"].ids),
            "snapshot16_k1":len(routes["snapshot16_k1"].ids),
            "snapshot16_k3":len(routes["snapshot16_k3"].ids),
            "public_parity_k1":parity1,"public_parity_k3":parity3,
            "selected":{name:route.source for name,route in routes.items()},
            "original_bytes_exact":True,
            "unknown_whole":sum(i==processor.unk_id() for i in whole_ids),
            "unknown_direct_k1":sum(i==processor.unk_id()
                                    for i in routes["direct_k1"].ids),
            "known_simplex":row.group=="known_simplex",
            "whole_protected":routes["direct_k1"].protected_known_word,
            "route_decision_reasons":{name:route.reason
                                      for name,route in routes.items()},
            "route_candidate_outcomes":{name:dict(sorted(Counter(
                c.outcome for c in route.candidates).items()))
                                      for name,route in routes.items()},
        }
        records.append(item)
    return records,signatures.hexdigest()


def summarize(records):
    return {
        "n":len(records),
        "whole_tokens":sum(r["whole"] for r in records),
        "direct_k1_tokens":sum(r["direct_k1"] for r in records),
        "direct_k3_tokens":sum(r["direct_k3"] for r in records),
        "snapshot16_k1_tokens":sum(r["snapshot16_k1"] for r in records),
        "snapshot16_k3_tokens":sum(r["snapshot16_k3"] for r in records),
        "public_parity_k1":sum(r["public_parity_k1"] for r in records),
        "public_parity_k3":sum(r["public_parity_k3"] for r in records),
        "direct_k1_compounds":sum(r["selected"]["direct_k1"]=="compound" for r in records),
        "direct_k3_compounds":sum(r["selected"]["direct_k3"]=="compound" for r in records),
        "snapshot16_k1_compounds":sum(r["selected"]["snapshot16_k1"]=="compound" for r in records),
        "snapshot16_k3_compounds":sum(r["selected"]["snapshot16_k3"]=="compound" for r in records),
        "unknown_whole_tokens":sum(r["unknown_whole"] for r in records),
        "unknown_direct_tokens":sum(r["unknown_direct_k1"] for r in records),
        "groups":{group:{
            "n":sum(r["group"]==group for r in records),
            "direct_k1":sum(r["direct_k1"] for r in records if r["group"]==group),
            "whole":sum(r["whole"] for r in records if r["group"]==group),
        } for group in sorted({r["group"] for r in records})},
    }


def timed_arm(rows,splitter,processor,arm):
    start=time.perf_counter_ns()
    totals=0
    selected=0
    for row in rows:
        word=row.word
        if arm=="codec_only":
            ids=processor.encode(word,out_type=int)
        else:
            route=route_one(word,splitter,processor,arm)
            ids=list(route.ids)
            selected+=route.source=="compound"
        if processor.decode(ids).encode("utf-8")!=word.encode("utf-8"):
            raise AssertionError("timed mode changed bytes")
        totals+=len(ids)
    return time.perf_counter_ns()-start,totals,selected


def timed_rounds(rows,splitter,processor,expected):
    observations=[]
    for i in range(TRIALS):
        order=list(ARMS[i%len(ARMS):]+ARMS[:i%len(ARMS)])
        elapsed={}
        for arm in order:
            ns,total,selected=timed_arm(rows,splitter,processor,arm)
            expected_counts = ((expected["whole_tokens"], 0) if arm == "codec_only"
                               else (expected[arm + "_tokens"],
                                     expected[arm + "_compounds"]))
            if (total, selected) != expected_counts:
                raise AssertionError("timed source-derived token counts changed")
            elapsed[arm]=ns
        observations.append({"round":i,"order":order,
                             **{a+"_ns":elapsed[a] for a in ARMS}})
        gc.collect()
    medians={arm+"_ns":statistics.median(v[arm+"_ns"] for v in observations)
             for arm in ARMS}
    return {
        "arms":list(ARMS),"rounds":observations,
        "rounds_sha256":hashlib.sha256(json.dumps(observations,sort_keys=True,
                                separators=(",",":")).encode()).hexdigest(),
        "median_ns":medians,
        "ratios":{
            "snapshot16_k1_over_direct_k1":medians["snapshot16_k1_ns"]/medians["direct_k1_ns"],
            "snapshot16_k3_over_direct_k3":medians["snapshot16_k3_ns"]/medians["direct_k3_ns"],
            "direct_k1_over_codec_only":medians["direct_k1_ns"]/medians["codec_only_ns"],
            "direct_k3_over_codec_only":medians["direct_k3_ns"]/medians["codec_only_ns"],
        },
    }


def run():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("affinity must support two real CPU cores")
    cpus=sorted(os.sched_getaffinity(0))
    if len(cpus)<2:
        raise RuntimeError("two cores not available")
    os.sched_setaffinity(0,cpus[:2])
    if len(os.sched_getaffinity(0))!=2 or os.environ.get("PYTHONHASHSEED")!="0":
        raise RuntimeError("require two CPU cores and PYTHONHASHSEED=0")
    lexicon,splits=previous.exp012.reference.make_fixture()
    if [len(splits[s]) for s in ("train","validation","test")]!=[122,98,93] or len(lexicon)!=37:
        raise AssertionError("source fixture differs from frozen EXP012")
    splitter=CompoundTokenizer(lexicon)
    outcome=[]
    with tempfile.TemporaryDirectory(prefix="tokenizer-exp025-") as directory:
        for family,cap,policy in GRID:
            sp,model=previous.train(
                family,cap,policy,splitter,lexicon,splits["train"],Path(directory))
            observations,signature=input_records(splits["test"],splitter,sp)
            stats=summarize(observations)
            timing=timed_rounds(splits["test"],splitter,sp,stats)
            outcome.append({
                "model":model,
                "test_rows":observations,
                "test_signature_sha256":signature,
                "test_summary":stats,
                "timing":timing,
            })
    return {
        "schema_version":1,"experiment":"EXP025",
        "environment":{
            "python":sys.version.split()[0],
            "sentencepiece":spm.__version__,
            "platform":platform.platform(),
            "hashseed":"0","cpu_affinity":sorted(os.sched_getaffinity(0)),
            "timing_unit":"nanoseconds",
        },
        "workload":{
            "source":"EXP008 authored synthetic, same EXP012 trainer",
            "train":len(splits["train"]),"validation":len(splits["validation"]),
            "test":len(splits["test"]),"lexicon_size":len(lexicon),
            "grid":[list(g) for g in GRID],"arms":list(ARMS),
            "rounds_per_model":TRIALS,"real_swedish_gold":False,
        },
        "source_sha256":{
            name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES
        },
        "models":outcome,
        "limits":[
            "Four trained SentencePiece codecs on source-neutral historical synthetic words.",
            "One-shot direct_k1 and k3 use only one source analyzer invocation, but results may differ on other adversarial tie-heavy vocabularies.",
            "No production API or default behavior changed.",
            "Token saving is not causal LM quality, real Swedish semantics or vLLM throughput.",
        ],
    }


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    if args.output.exists():
        parser.error("never overwrite completed evidence")
    receipt=run()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(receipt,sort_keys=True,indent=2,
                                      ensure_ascii=False)+"\n",encoding="utf-8")
    for item in receipt["models"]:
        model=item["model"]
        print(json.dumps({"family":model["family"],"policy":model["policy"],
                          "vocab":model["realized_vocab"],
                          "test":item["test_summary"],
                          "ratios":item["timing"]["ratios"],
                          "median_ms":{k:v/1e6 for k,v in item["timing"]["median_ns"].items()},
                          },sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
