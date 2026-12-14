"""EXP008 frozen, source-verified synthetic tokenizer ablation and receipt runner."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import time

from tokenizer_engine.compounds import CompoundTokenizer, CompoundAnalysis, CompoundPiece
from fixture import make_fixture, Row

ARMS = ("no_split", "greedy_exact", "dp_exact", "dp_s", "dp_s_edit", "dp_s_edit_e")


def greedy_exact(word: str, vocab: dict[str, int], *, max_parts: int = 4) -> CompoundAnalysis:
    if word in vocab:
        return one_piece(word, word, "recognized")
    pieces = []
    pos = 0
    while pos < len(word) and len(pieces) < max_parts:
        matches = [lemma for lemma in vocab if word.startswith(lemma, pos)]
        if not matches:
            break
        lemma = min(matches, key=lambda x: (-len(x), x))
        nxt = pos + len(lemma)
        pieces.append(CompoundPiece(lemma, lemma, pos, nxt,
                                    len(word[:pos].encode()), len(word[:nxt].encode())))
        pos = nxt
    if pos != len(word) or len(pieces) < 2:
        return one_piece(word, None, "unknown")
    return CompoundAnalysis(word, tuple(pieces), 0.0, "recognized")


def one_piece(word: str, lemma: str | None, status: str) -> CompoundAnalysis:
    return CompoundAnalysis(word, (CompoundPiece(word, lemma, 0, len(word), 0,
                                                len(word.encode())),), 0.0, status)


def predict(word: str, arm: str, vocab: dict[str, int], models: dict[str, CompoundTokenizer]):
    if arm == "no_split":
        return one_piece(word, word if word in vocab else None,
                         "recognized" if word in vocab else "unknown")
    if arm == "greedy_exact":
        return greedy_exact(word, vocab)
    return models[arm].analyze(word)[0]


def summarize(rows: list[Row], predicted: list[CompoundAnalysis]) -> dict:
    n = len(rows)
    exact = lemma = round_trip = abstain = false_splits = 0
    tp = fp = fn = 0
    groups = {}
    for row, output in zip(rows, predicted):
        boundaries = set(output.boundaries)
        gold = set(row.cuts)
        cut_match = boundaries == gold
        lemma_match = cut_match and tuple(p.lexeme for p in output.pieces) == row.lexemes
        exact += cut_match
        lemma += lemma_match
        round_trip += output.verify_round_trip()
        abstain += output.status == "unknown"
        false_splits += (row.group == "known_simplex" and len(output.pieces) > 1)
        tp += len(boundaries & gold)
        fp += len(boundaries - gold)
        fn += len(gold - boundaries)
        bucket = groups.setdefault(row.group, {"n":0,"exact":0,"lemma_exact":0,"abstain":0,"false_splits":0})
        bucket["n"] += 1
        bucket["exact"] += cut_match
        bucket["lemma_exact"] += lemma_match
        bucket["abstain"] += output.status == "unknown"
        bucket["false_splits"] += row.group == "known_simplex" and len(output.pieces) > 1
    p = tp/(tp+fp) if tp+fp else 0.
    r = tp/(tp+fn) if tp+fn else 0.
    return {"n":n,"exact":exact,"exact_rate":exact/n,"lemma_exact":lemma,
            "lemma_exact_rate":lemma/n,"utf8_roundtrips":round_trip,
            "abstain":abstain,"false_splits":false_splits,
            "tp":tp,"fp":fp,"fn":fn,"precision":p,"recall":r,
            "f1":2*p*r/(p+r) if p+r else 0.,"by_group":groups}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if len(args.source_commit)!=40 or any(c not in "0123456789abcdef" for c in args.source_commit):
        parser.error("requires exact frozen source commit")
    if args.output.exists():
        parser.error("refuse to overwrite evidence")
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:
        raise RuntimeError("benchmark must use exactly two CPU affinity cores")
    root=Path(__file__).resolve().parents[2]
    source_paths=(root/"src/tokenizer_engine/compounds.py",Path(__file__),Path(__file__).with_name("fixture.py"))
    sources={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    vocab,splits=make_fixture()
    fixture_hash=hashlib.sha256(json.dumps(
        {k:[asdict(row) for row in v] for k,v in splits.items()},
        ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    configs={"dp_exact": dict(allow_s=False,allow_drop_e_s=False),
             "dp_s": dict(allow_s=True,allow_drop_e_s=False),
             "dp_s_edit": dict(allow_s=True,allow_drop_e_s=True),
             "dp_s_edit_e": dict(allow_s=True,allow_e=True,allow_drop_e_s=True)}
    models={name:CompoundTokenizer(vocab,**opts) for name,opts in configs.items()}
    results={}; per_row=[]
    for name in ARMS:
        began=time.perf_counter()
        scored={}
        for split,rows in splits.items():
            outputs=[predict(row.word,name,vocab,models) for row in rows]
            for row,ans in zip(rows,outputs):
                per_row.append({"arm":name,"split":split,"source_id":row.source_id,
                                "group":row.group,"word":row.word,"gold_cuts":row.cuts,
                                "gold_lexemes":row.lexemes,"pred_cuts":ans.boundaries,
                                "pred_lexemes":[p.lexeme for p in ans.pieces],
                                "status":ans.status,"score":ans.score,
                                "round_trip":ans.verify_round_trip()})
            scored[split]=summarize(rows,outputs)
        results[name]={"metrics":scored,"elapsed_seconds":time.perf_counter()-began}
    if sources!={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}:
        raise RuntimeError("source changed during run")
    receipt={"experiment":"008","synthetic_only":True,"source_commit":args.source_commit,
             "source_sha256":sources,"fixture_sha256":fixture_hash,
             "cpu_affinity":affinity,"python":platform.python_version(),
             "lexicon_size":len(vocab),"arms":list(ARMS),
             "split_sizes":{key:len(value) for key,value in splits.items()},
             "defaults":{"split_penalty":2.0,"linker_penalty":0.8,
                         "edit_penalty":0.5,"whole_bonus":1.5,"unknown_score":0.0},
             "results":results,"per_row":per_row}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as handle:
        json.dump(receipt,handle,ensure_ascii=False,sort_keys=True,allow_nan=False)
        handle.write("\n")
    print(json.dumps({arm:result["metrics"]["test"] for arm,result in results.items()},
                     ensure_ascii=False,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
