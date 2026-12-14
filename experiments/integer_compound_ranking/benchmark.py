"""EXP018: paired old-float vs opt-in integer-score lexical ranking.

Uses authored EXP008 fixture, two CPU cores, zero trained models.
The quantized objective is new; semantic segmentation accuracy is not scored.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import time

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_integer_ranking import StableCompoundRanker

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"compound_lattice"))
from fixture import make_fixture   # noqa: E402
sys.path.pop(0)
ROUNDS = 9


def fingerprint(analysis):
    return tuple((p.start,p.end,p.lexeme,p.linker,p.edit) for p in analysis.pieces)


def run():
    lexicon,cohorts=make_fixture()
    words=sorted(row.word for rows in cohorts.values() for row in rows)
    if len(words)!=313 or len(set(words))!=313:
        raise ValueError("unexpected frozen fixture size")
    splitter=CompoundTokenizer(lexicon)
    start=time.perf_counter_ns()
    ranker=StableCompoundRanker(splitter,digits=12)
    compile_lexicon_ns=time.perf_counter_ns()-start
    lattices=tuple(ranker.compile_word(word) for word in words)
    changed=[]
    for word,lattice in zip(words,lattices):
        legacy=splitter.analyze(word,top_k=16)
        current=ranker.rank_compiled(lattice,top_k=16)
        if fingerprint(legacy[0])!=fingerprint(current[0].analysis):
            changed.append({"word":word,"legacy":fingerprint(legacy[0]),
                            "integer":fingerprint(current[0].analysis)})
        if any(not x.analysis.verify_round_trip() for x in current):
            raise ValueError("integer output lost UTF-8 bytes")
        for k in (1,2,3,8,16):
            if current[:k]!=ranker.rank_compiled(lattice,top_k=k):
                raise ValueError("non-prefix-stable integer ranking")
    scenarios={
        "float_16": lambda:tuple(splitter.analyze(w,top_k=16) for w in words),
        "integer_compile_and_16": lambda:tuple(ranker.rank(w,top_k=16) for w in words),
        "integer_reuse_edges_16": lambda:tuple(
            ranker.rank_compiled(lattice,top_k=16) for lattice in lattices),
        "float_1_3_8":lambda:tuple(tuple(splitter.analyze(w,top_k=k)
                                  for k in (1,3,8)) for w in words),
        "integer_reuse_edges_1_3_8": lambda:tuple(tuple(ranker.rank_compiled(lattice,top_k=k)
                                  for k in (1,3,8)) for lattice in lattices),
    }
    reference={key:op() for key,op in scenarios.items()}
    times={key:[] for key in scenarios}
    names=tuple(scenarios)
    for index in range(ROUNDS):
        sequence=names if index%2==0 else names[::-1]
        for name in sequence:
            began=time.perf_counter_ns()
            answer=scenarios[name]()
            elapsed=time.perf_counter_ns()-began
            if answer!=reference[name]:
                raise ValueError("ranking changed during timing")
            times[name].append(elapsed)
    medians={k:statistics.median(v) for k,v in times.items()}
    return {
        "source_fixture":"EXP008 authored synthetic",
        "words":len(words),
        "lexemes":len(lexicon),
        "ranking_changed_first_choice":len(changed),
        "changed_first_choice":changed,
        "rounds":ROUNDS,
        "quantized_score_digits":ranker.profile.digits,
        "ranker_fingerprint":ranker.profile.fingerprint,
        "lexicon_compile_ns":compile_lexicon_ns,
        "times_ns":times,
        "medians_ns":medians,
        "float16_over_integer_compile_and_rank16_ratio":
            medians["float_16"]/medians["integer_compile_and_16"],
        "float16_over_integer_reuse_edges16_ratio":
            medians["float_16"]/medians["integer_reuse_edges_16"],
        "float_repeated_1_3_8_over_integer_cached_1_3_8_ratio":
            medians["float_1_3_8"]/medians["integer_reuse_edges_1_3_8"],
        "all_rankings_prefix_stable":True,
        "all_utf8_round_trips":True,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error("never overwrite completed evidence")
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:raise RuntimeError("two CPU affinity cores required")
    files=(PROJECT/"src/tokenizer_engine/compounds.py",
           PROJECT/"src/tokenizer_engine/compound_integer_ranking.py",
           HERE.parent/"compound_lattice/fixture.py",Path(__file__))
    before={str(f.relative_to(PROJECT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    data=run()
    after={str(f.relative_to(PROJECT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    if before!=after:raise RuntimeError("source changed during measurement")
    receipt={"experiment":"018","synthetic_only":True,"python":platform.python_version(),
             "cpu_affinity":affinity,"source_sha256":before,**data}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as file:
        json.dump(receipt,file,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)
        file.write("\n")
    print(json.dumps({k:receipt[k] for k in (
        "words","ranking_changed_first_choice","medians_ns",
        "float16_over_integer_compile_and_rank16_ratio",
        "float16_over_integer_reuse_edges16_ratio")},indent=2))


if __name__=="__main__":main()
