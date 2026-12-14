"""EXP018 amendment04: fair one-DP snapshot comparison, synthetic only."""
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
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_integer_ranking import StableCompoundRanker

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"compound_lattice"))
from fixture import make_fixture   # noqa: E402
sys.path.pop(0)
ROUNDS=9
KS=(1,3,8)


def run():
    lexicon,cohorts=make_fixture()
    words=sorted(r.word for rows in cohorts.values() for r in rows)
    if len(words)!=313 or len(set(words))!=313:
        raise ValueError("unexpected frozen data")
    splitter=CompoundTokenizer(lexicon)
    ranker=StableCompoundRanker(splitter)
    compiled=tuple(ranker.compile_word(word) for word in words)

    def float_repeated():
        return tuple(tuple(splitter.decide(w,top_k=k) for k in KS) for w in words)

    def float_snapshot():
        return tuple(tuple(prepare_compound(splitter,w).decision_top_k(k) for k in KS)
                     for w in words)  # intentionally repeated for strict reference only

    def float_snapshot_once():
        return tuple(tuple(s.decision_top_k(k) for k in KS)
                     for w in words for s in (prepare_compound(splitter,w),))

    def integer_once():
        return tuple(tuple(s.decision_top_k(k) for k in KS)
                     for w in words for s in (ranker.prepare(w),))

    def integer_compiled_once():
        return tuple(tuple(s.decision_top_k(k) for k in KS)
                     for lattice in compiled for s in (ranker.prepare_compiled(lattice),))

    # Do NOT time float_snapshot() above: it intentionally reconstructs each
    # snapshot and would be an unfair comparison to existing EXP016 reuse.
    scenarios={
        "float_repeated":float_repeated,
        "float_snapshot_once":float_snapshot_once,
        "integer_compile_and_snapshot_once":integer_once,
        "integer_precompiled_snapshot_once":integer_compiled_once,
    }
    reference={key:fn() for key,fn in scenarios.items()}
    for key,answers in reference.items():
        if len(answers)!=len(words):
            raise ValueError("incomplete test group "+key)
        if any(len(row)!=len(KS) or any(not v.safe.verify_round_trip() for v in row)
               for row in answers):
            raise ValueError("invalid original UTF-8 output")
    timings={name:[] for name in scenarios}
    names=tuple(scenarios)
    for i in range(ROUNDS):
        sequence=names if i%2==0 else names[::-1]
        for name in sequence:
            began=time.perf_counter_ns()
            current=scenarios[name]()
            elapsed=time.perf_counter_ns()-began
            if current!=reference[name]:
                raise ValueError("timed ranking changed from reference")
            timings[name].append(elapsed)
    medians={k:statistics.median(v) for k,v in timings.items()}
    return {"words":313,"queries_per_word":list(KS),"rounds":ROUNDS,
            "timings_ns":timings,"medians_ns":medians,
            "float_repeat_over_integer_once":
                medians["float_repeated"]/medians["integer_compile_and_snapshot_once"],
            "float_snapshot_once_over_integer_once":
                medians["float_snapshot_once"]/medians["integer_compile_and_snapshot_once"],
            "float_snapshot_once_over_integer_precompiled":
                medians["float_snapshot_once"]/medians["integer_precompiled_snapshot_once"],
            "all_output_bytes_exact":True,"synthetic_only":True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error("completed receipt already exists")
    cpu=sorted(os.sched_getaffinity(0))
    if len(cpu)!=2:raise RuntimeError("two CPU affinity cores required")
    files=(PROJECT/"src/tokenizer_engine/compounds.py",
           PROJECT/"src/tokenizer_engine/compound_snapshot.py",
           PROJECT/"src/tokenizer_engine/compound_integer_ranking.py",
           HERE.parent/"compound_lattice/fixture.py",Path(__file__))
    before={str(f.relative_to(PROJECT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    outputs=run()
    if before!={str(f.relative_to(PROJECT)):hashlib.sha256(f.read_bytes()).hexdigest()
               for f in files}:raise RuntimeError("source changed during measurement")
    receipt={"experiment":"018-snapshot","python":platform.python_version(),
             "cpu_affinity":cpu,"source_sha256":before,**outputs}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as file:
        json.dump(receipt,file,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)
        file.write("\n")
    print(json.dumps({k:receipt[k] for k in ("medians_ns",
         "float_repeat_over_integer_once","float_snapshot_once_over_integer_once",
         "float_snapshot_once_over_integer_precompiled")},indent=2))


if __name__=="__main__":main()
