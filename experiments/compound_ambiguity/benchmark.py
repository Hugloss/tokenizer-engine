"""EXP009: fixed no-refit lexical-ambiguity risk and abstention evaluation."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform

from tokenizer_engine.compounds import CompoundTokenizer
from fixture import make_fixture

ARMS=("ranked","conservative")
GROUPS=("collision_simplex","collision_compound","novel_s_compound",
        "whole_only","unknown")


def summarize(rows, observations):
    n=len(rows)
    exact=recognized=abstained=tp=fp=fn=round_trip=0
    by_group={}
    for row,r in zip(rows,observations):
        pred=set(r["cuts"]);gold=set(row.cuts)
        correct=pred==gold
        exact+=correct
        recognized+=r["status"]=="recognized"
        abstained+=r["abstained"]
        round_trip+=r["round_trip"]
        tp+=len(pred&gold);fp+=len(pred-gold);fn+=len(gold-pred)
        b=by_group.setdefault(row.group,{"n":0,"correct":0,"abstained":0,
                                         "false_splits":0,"missed_splits":0})
        b["n"]+=1;b["correct"]+=correct;b["abstained"]+=r["abstained"]
        b["false_splits"]+=not gold and bool(pred)
        b["missed_splits"]+=bool(gold) and not bool(pred)
    p=tp/(tp+fp) if tp+fp else 0
    rec=tp/(tp+fn) if tp+fn else 0
    coverage=(n-abstained)/n
    correct_on_nonabstained=sum(
        set(row.cuts)==set(obs["cuts"]) and not obs["abstained"]
        for row,obs in zip(rows,observations))
    return {"n":n,"correct":exact,"accuracy":exact/n,"recognized":recognized,
            "abstained":abstained,"coverage":coverage,
            "correct_nonabstained":correct_on_nonabstained,
            "selective_accuracy":correct_on_nonabstained/(n-abstained) if n!=abstained else None,
            "utf8_roundtrips":round_trip,"tp":tp,"fp":fp,"fn":fn,
            "precision":p,"recall":rec,"f1":2*p*rec/(p+rec) if p+rec else 0,
            "by_group":by_group}


def run():
    vocab,splits=make_fixture()
    t=CompoundTokenizer(vocab)
    per_row=[]; metrics={}
    for arm in ARMS:
        metrics[arm]={}
        for split,rows in splits.items():
            observations=[]
            for row in rows:
                decision=t.decide(row.word,top_k=3)
                original=t.analyze(row.word)[0]
                out=original if arm=="ranked" else decision.safe
                if arm=="ranked" and (out.boundaries != decision.suggested.boundaries
                                      or out.status != decision.suggested.status):
                    raise AssertionError("decision changed original ranking")
                record={
                    "arm":arm,"split":split,"source_id":row.source_id,
                    "group":row.group,"word":row.word,"gold_cuts":row.cuts,
                    "cuts":out.boundaries,"lexemes":[p.lexeme for p in out.pieces],
                    "status":out.status,
                    "abstained":decision.abstained if arm=="conservative" else False,
                    "reason":decision.reason,
                    "had_whole":decision.whole_word is not None,
                    "had_compound":decision.competing_compound is not None,
                    "round_trip":out.verify_round_trip(),
                    "suggested_split":decision.suggested.is_compound,
                    "whole_round_trip":decision.whole_word.verify_round_trip()
                    if decision.whole_word else None
                }
                observations.append(record);per_row.append(record)
            metrics[arm][split]=summarize(rows,observations)
    return vocab,splits,metrics,per_row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if len(args.source_commit)!=40 or any(c not in "0123456789abcdef" for c in args.source_commit):
        parser.error("requires exact frozen source commit")
    if args.output.exists():parser.error("refuse to overwrite evidence")
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:raise RuntimeError("two CPU affinity cores required")
    root=Path(__file__).resolve().parents[2]
    sources=(root/"src/tokenizer_engine/compounds.py",Path(__file__),Path(__file__).with_name("fixture.py"))
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    lexicon,splits,metrics,records=run()
    if hashes!={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}:
        raise RuntimeError("source changed during run")
    fixture_hash=hashlib.sha256(json.dumps(
        {name:[asdict(r) for r in rows] for name,rows in splits.items()},
        ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    receipt={"experiment":"009","synthetic_only":True,"source_commit":args.source_commit,
             "source_sha256":hashes,"fixture_sha256":fixture_hash,
             "cpu_affinity":affinity,"python":platform.python_version(),
             "lexicon_size":len(lexicon),"cohorts":{s:len(rows) for s,rows in splits.items()},
             "arms":list(ARMS),"metrics":metrics,"per_row":records}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(receipt,out,sort_keys=True,ensure_ascii=False,allow_nan=False)
        out.write("\n")
    print(json.dumps({arm:metrics[arm]["test"] for arm in ARMS},
                     ensure_ascii=False,sort_keys=True,indent=2))


if __name__=="__main__":main()
