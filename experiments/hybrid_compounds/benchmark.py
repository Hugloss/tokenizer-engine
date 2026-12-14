"""EXP012: hybrid whole-word/component SentencePiece with byte-exact adaptive routing.

Experimental only; loads the frozen EXP011 trainer/UTF-8 helpers rather than
copying them into the task-neutral tokenizer package.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import statistics
import tempfile
import time

import sentencepiece as spm
from tokenizer_engine.compounds import CompoundTokenizer

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
EXP=HERE.parent
REFERENCE=EXP/"marker_free_compounds/benchmark.py"
spec=importlib.util.spec_from_file_location("exp011_reference",REFERENCE)
reference=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)

FAMILIES=reference.FAMILIES
CAPS=reference.CAPS
POLICIES=("raw","hybrid")
MODES=("whole","components","adaptive")
SPLITS=reference.SPLITS


def mixed_training_text(rows,vocab,splitter,policy:str):
    if policy not in POLICIES:
        raise ValueError("invalid policy")
    words=[row.word for row in rows]*8+sorted(vocab)
    lines=[]
    for repeat in range(8):
        for row in rows:
            if policy=="raw" or repeat%2==0:
                lines.append(row.word)
            else:
                lines.extend(reference.surface_parts(row.word,splitter))
    lines.extend(sorted(vocab))
    text="\n".join(lines)+"\n"
    n_bytes=sum(len(w.encode("utf-8")) for w in words)
    if sum(len(part.encode("utf-8")) for part in lines)!=n_bytes:
        raise ValueError("input byte exposure changed")
    return text,{"source_words":len(words),"training_lines":len(lines),
                 "original_utf8_bytes":n_bytes,
                 "prepared_utf8_bytes":len(text.encode("utf-8")),
                 "added_newline_bytes":len(lines)-len(words),
                 "segmented_repetitions":0 if policy=="raw" else 4}


def route_ids(word:str,processor,splitter):
    whole=reference.encode_word(word,processor,splitter,"whole")[0]
    comp,n=reference.encode_word(word,processor,splitter,"components")
    return {"whole":(whole,1,"whole"),"components":(comp,n,"components"),
            "adaptive":(comp,n,"components") if len(comp)<len(whole)
                       else (whole,1,"whole")}


def evaluate(rows,processor,splitter,family,cap,policy,split):
    records={mode:[] for mode in MODES}
    for row in rows:
        streams=route_ids(row.word,processor,splitter)
        for mode,(ids,segments,chosen) in streams.items():
            if not ids:
                raise RuntimeError(f"zero tokens for {row.source_id} route {mode}")
            reconstructed=processor.decode(ids)
            exact=reconstructed.encode("utf-8")==row.word.encode("utf-8")
            records[mode].append({
                "family":family,"cap":cap,"policy":policy,"mode":mode,
                "split":split,"source_id":row.source_id,"group":row.group,
                "word":row.word,"n_bytes":len(row.word.encode("utf-8")),
                "tokens":len(ids),"segments":segments,"selected_route":chosen,
                "unknown_tokens":sum(idx==processor.unk_id() for idx in ids),
                "round_trip":exact})
    results={}
    for mode,group in records.items():
        numbers=[r["tokens"] for r in group]
        total=sum(numbers)
        results[mode]={
            "n":len(group),"tokens_total":total,
            "tokens_per_word":statistics.mean(numbers),
            "median_tokens":statistics.median(numbers),
            "original_bytes":sum(r["n_bytes"] for r in group),
            "bytes_per_token":sum(r["n_bytes"] for r in group)/total,
            "roundtrips":sum(r["round_trip"] for r in group),
            "unknown_tokens":sum(r["unknown_tokens"] for r in group),
            "selected_components":sum(r["selected_route"]=="components" for r in group),
            "by_group":{name:{"n":len(sub),"token_sum":sum(r["tokens"] for r in sub),
                              "selected_components":sum(r["selected_route"]=="components" for r in sub),
                              "roundtrips":sum(r["round_trip"] for r in sub)}
                        for name in sorted({r["group"] for r in group})
                        for sub in [[r for r in group if r["group"]==name]]}}
    return records,results


def run():
    vocab,splits=reference.make_fixture()
    splitter=CompoundTokenizer(vocab)
    fits=[];per_row=[]; observations={}
    with tempfile.TemporaryDirectory(prefix="tokenizer-exp012-") as dirname:
        folder=Path(dirname)
        for family in FAMILIES:
            for cap in CAPS:
                for policy in POLICIES:
                    content,training=mixed_training_text(splits["train"],vocab,splitter,policy)
                    inputfile=folder/f"train_{family}_{cap}_{policy}.txt"
                    inputfile.write_text(content,encoding="utf-8")
                    prefix=folder/f"model_{family}_{cap}_{policy}"
                    conf=reference.options(family,cap,inputfile,prefix)
                    start=time.perf_counter()
                    spm.SentencePieceTrainer.train(**conf)
                    duration=time.perf_counter()-start
                    model_path=prefix.with_suffix(".model")
                    sp=spm.SentencePieceProcessor(model_file=str(model_path))
                    if sp.vocab_size()>cap:
                        raise ValueError("realized vocab exceeds requested cap")
                    metrics={}
                    for split in SPLITS:
                        records,stats=evaluate(splits[split],sp,splitter,
                                               family,cap,policy,split)
                        metrics[split]=stats
                        for mode in MODES:
                            per_row.extend(records[mode])
                            observations[family,cap,policy,mode,split]=records[mode]
                    fits.append({"family":family,"requested_cap":cap,"policy":policy,
                                 "actual_vocab":sp.vocab_size(),
                                 "model_sha256":hashlib.sha256(model_path.read_bytes()).hexdigest(),
                                 "training_sha256":hashlib.sha256(content.encode("utf-8")).hexdigest(),
                                 "training":training,"fit_seconds":duration,
                                 "trainer_options":{k:v for k,v in conf.items() if k not in ("input","model_prefix")},
                                 "metrics":metrics})
    comparisons=[]
    for family in FAMILIES:
        for cap in CAPS:
            base=observations[family,cap,"raw","whole","test"]
            raw_adapt=observations[family,cap,"raw","adaptive","test"]
            hybrid_adapt=observations[family,cap,"hybrid","adaptive","test"]
            hybrid_whole=observations[family,cap,"hybrid","whole","test"]
            comparisons.append({"family":family,"requested_cap":cap,
                                "raw_inference":reference.paired(base,raw_adapt),
                                "hybrid_vs_raw":reference.paired(base,hybrid_adapt),
                                "hybrid_inference":reference.paired(hybrid_whole,hybrid_adapt)})
    return {"fits":fits,"per_row":per_row,"comparisons":comparisons,
            "sizes":{k:len(v) for k,v in splits.items()},
            "lexicon_size":len(vocab)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error("never overwrite completed evidence")
    if len(args.source_commit)!=40 or any(c not in "0123456789abcdef" for c in args.source_commit):
        parser.error("requires exact frozen source commit")
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:
        raise RuntimeError("two CPU affinity cores required")
    sources=(PROJECT/"src/tokenizer_engine/compounds.py",
             EXP/"compound_lattice/fixture.py",REFERENCE,Path(__file__))
    hashes={str(p.relative_to(PROJECT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sources}
    res=run()
    if hashes!={str(p.relative_to(PROJECT)):hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sources}:
        raise RuntimeError("source changed during fit")
    receipt={"experiment":"012","synthetic_only":True,"source_commit":args.source_commit,
             "source_sha256":hashes,"cpu_affinity":affinity,
             "python":platform.python_version(),"sentencepiece":spm.__version__,
             "families":list(FAMILIES),"requested_caps":list(CAPS),
             "policies":list(POLICIES),"modes":list(MODES),**res}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(receipt,out,sort_keys=True,ensure_ascii=False,allow_nan=False)
        out.write("\n")
    print(json.dumps(res["comparisons"],ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
