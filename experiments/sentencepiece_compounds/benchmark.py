"""EXP010: fixed-budget SentencePiece BPE/Unigram with optional compound markers.

This trains small *synthetic* tokenizers. It does NOT train a language model,
and token fertility is not a causal bits-per-byte / perplexity measurement.
"""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import sys
import tempfile
import time

import sentencepiece as spm
from tokenizer_engine.compounds import CompoundTokenizer

BASE=Path(__file__).resolve().parents[1]/"compound_lattice"
sys.path.insert(0,str(BASE))
from fixture import make_fixture  # noqa: E402

MARKER="<|cmp|>"
MODELS=("bpe","unigram")
BUDGETS=(384,512)
POLICIES=("raw","compound")
TRAIN_REPETITIONS=8


def insert_markers(word:str, model:CompoundTokenizer)->tuple[str,int]:
    if not isinstance(word,str) or MARKER in word or "\n" in word or "\r" in word:
        raise ValueError("input contains reserved marker or unsupported newlines")
    analysis=model.analyze(word)[0]
    if not analysis.verify_round_trip():
        raise ValueError("presegmentation changed original bytes")
    parts=[piece.surface for piece in analysis.pieces]
    prepared=MARKER.join(parts)
    if prepared.replace(MARKER,"")!=word:
        raise ValueError("word did not roundtrip through marker insertion")
    return prepared,len(parts)-1


def trainer_options(kind:str,budget:int,aware:bool,source:Path,prefix:Path)->dict:
    if kind not in MODELS or budget not in BUDGETS:
        raise ValueError("unsupported frozen arm or cap")
    options={
        "input":str(source),"model_prefix":str(prefix),
        "model_type":kind,"vocab_size":budget,
        "character_coverage":1.0,"byte_fallback":True,
        "hard_vocab_limit":False,"num_threads":2,
        "input_sentence_size":0,"shuffle_input_sentence":False,
        "normalization_rule_name":"identity",
        "add_dummy_prefix":False,"remove_extra_whitespaces":False,
        "split_by_whitespace":False,
        "bos_id":-1,"eos_id":-1,"pad_id":-1,"unk_id":0
    }
    if aware:
        options["user_defined_symbols"]=[MARKER]
    return options


def build_training_text(rows,lexicon:dict[str,int],model,aware:bool)->tuple[str,dict]:
    words=[row.word for row in rows]*TRAIN_REPETITIONS + sorted(lexicon)
    original_bytes=sum(len(w.encode("utf-8")) for w in words)
    if aware:
        pairs=[insert_markers(w,model) for w in words]
    else:
        pairs=[(w,0) for w in words]
    sentences=[line for line,n in pairs]
    text="\n".join(sentences)+"\n"
    return text,{"training_sentences":len(words),
                 "original_utf8_bytes":original_bytes,
                 "prepared_utf8_bytes":sum(len(line.encode("utf-8")) for line in sentences),
                 "inserted_markers":sum(n for _,n in pairs),
                 "markers_as_extra_text_bytes":sum(n for _,n in pairs)*len(MARKER.encode("utf-8"))}


def evaluate_rows(rows,processor,compound,aware:bool,kind:str,budget:int,split:str)->tuple[list[dict],dict]:
    records=[]
    for row in rows:
        prepared,expected=(insert_markers(row.word,compound) if aware else (row.word,0))
        encoded=processor.encode(prepared,out_type=int)
        decoded=processor.decode(encoded)
        if decoded!=prepared:
            raise RuntimeError(f"SentencePiece failed exact prepared-text reconstruction: {row.source_id}")
        clean=decoded.replace(MARKER,"") if aware else decoded
        if clean.encode("utf-8")!=row.word.encode("utf-8"):
            raise RuntimeError(f"UTF8 round trip failed for {row.source_id}")
        marker_id=processor.piece_to_id(MARKER) if aware else -1
        observed_markers=sum(idx==marker_id for idx in encoded) if aware else 0
        if observed_markers!=expected:
            raise RuntimeError(f"marker token count disagrees with inserted boundaries: {row.source_id}")
        if not encoded:
            raise RuntimeError("empty tokenization for nonempty input")
        records.append({
            "kind":kind,"budget":budget,"policy":"compound" if aware else "raw",
            "split":split,"source_id":row.source_id,"group":row.group,"word":row.word,
            "n_bytes":len(row.word.encode("utf-8")),
            "tokens":len(encoded),"markers":observed_markers,
            "unk_tokens":sum(idx==processor.unk_id() for idx in encoded),
            "round_trip":clean==row.word
        })
    tokens=[r["tokens"] for r in records]
    return records,{
        "n":len(records),"tokens_total":sum(tokens),
        "mean_tokens_per_word":statistics.mean(tokens),
        "median_tokens_per_word":statistics.median(tokens),
        "utf8_bytes_total":sum(r["n_bytes"] for r in records),
        "bytes_per_token":sum(r["n_bytes"] for r in records)/sum(tokens),
        "marker_tokens_total":sum(r["markers"] for r in records),
        "unknown_tokens_total":sum(r["unk_tokens"] for r in records),
        "exact_roundtrips":sum(r["round_trip"] for r in records),
        "by_group":{name:{"n":len(sub),"token_sum":sum(r["tokens"] for r in sub),
                          "marker_sum":sum(r["markers"] for r in sub)}
                    for name in sorted({r["group"] for r in records})
                    for sub in [[r for r in records if r["group"]==name]]}
    }


def run()->dict:
    lexicon,splits=make_fixture()
    compound=CompoundTokenizer(lexicon)
    results=[];per_row=[]
    with tempfile.TemporaryDirectory(prefix="tokenizer-exp010-") as dirname:
        folder=Path(dirname)
        for kind in MODELS:
            for budget in BUDGETS:
                for policy in POLICIES:
                    aware=policy=="compound"
                    source=folder/f"train_{kind}_{budget}_{policy}.txt"
                    content,training=build_training_text(splits["train"],lexicon,compound,aware)
                    source.write_text(content,encoding="utf-8")
                    prefix=folder/f"model_{kind}_{budget}_{policy}"
                    options=trainer_options(kind,budget,aware,source,prefix)
                    started=time.perf_counter()
                    spm.SentencePieceTrainer.train(**options)
                    elapsed=time.perf_counter()-started
                    model_path=prefix.with_suffix(".model")
                    model_bytes=model_path.read_bytes()
                    sp=spm.SentencePieceProcessor(model_file=str(model_path))
                    if sp.vocab_size()>budget:
                        raise ValueError("trained model exceeded requested vocabulary cap")
                    recs,metrics={},{}
                    for split in ("validation","test"):
                        recs[split],metrics[split]=evaluate_rows(
                            splits[split],sp,compound,aware,kind,budget,split)
                        per_row.extend(recs[split])
                    results.append({
                        "kind":kind,"requested_vocab_cap":budget,"policy":policy,
                        "actual_vocab_size":sp.vocab_size(),
                        "model_sha256":hashlib.sha256(model_bytes).hexdigest(),
                        "training_seconds":elapsed,
                        "training":training,
                        "training_file_sha256":hashlib.sha256(content.encode("utf-8")).hexdigest(),
                        "trainer_options":{k:v for k,v in options.items()
                                           if k not in ("input","model_prefix")},
                        "metrics":metrics
                    })
    comparisons=[]
    for kind in MODELS:
        for budget in BUDGETS:
            raw=next(x for x in results if x["kind"]==kind and x["requested_vocab_cap"]==budget and x["policy"]=="raw")
            cmp=next(x for x in results if x["kind"]==kind and x["requested_vocab_cap"]==budget and x["policy"]=="compound")
            if raw["training"]["original_utf8_bytes"]!=cmp["training"]["original_utf8_bytes"]:
                raise AssertionError("raw training bytes differed across policies")
            total_raw=raw["metrics"]["test"]["tokens_total"]
            total_cmp=cmp["metrics"]["test"]["tokens_total"]
            comparisons.append({"kind":kind,"requested_vocab_cap":budget,
                                "n":raw["metrics"]["test"]["n"],
                                "raw_tokens":total_raw,"compound_tokens":total_cmp,
                                "delta_compound_minus_raw":total_cmp-total_raw,
                                "raw_actual_vocab":raw["actual_vocab_size"],
                                "compound_actual_vocab":cmp["actual_vocab_size"]})
    return {"results":results,"per_row":per_row,"comparisons":comparisons,
            "split_sizes":{k:len(rows) for k,rows in splits.items()},
            "lexicon_size":len(lexicon)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if len(args.source_commit)!=40 or any(c not in "0123456789abcdef" for c in args.source_commit):
        parser.error("requires exact frozen source commit")
    if args.output.exists():parser.error("never overwrite completed evidence")
    affinity=sorted(os.sched_getaffinity(0))
    if len(affinity)!=2:raise RuntimeError("two CPU affinity cores required")
    root=Path(__file__).resolve().parents[2]
    sources=(root/"src/tokenizer_engine/compounds.py",
             root/"experiments/compound_lattice/fixture.py",
             Path(__file__))
    fingerprints={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sources}
    results=run()
    if fingerprints!={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sources}:
        raise RuntimeError("source changed while fitting")
    data={"experiment":"010","synthetic_only":True,"source_commit":args.source_commit,
          "source_sha256":fingerprints,"cpu_affinity":affinity,
          "python":platform.python_version(),"sentencepiece":spm.__version__,
          "requested_vocab_caps":list(BUDGETS),"kinds":list(MODELS),"policies":list(POLICIES),
          **results}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as file:
        json.dump(data,file,ensure_ascii=False,allow_nan=False,sort_keys=True)
        file.write("\n")
    print(json.dumps(results["comparisons"],ensure_ascii=False,indent=2))


if __name__=="__main__":main()
