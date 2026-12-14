"""EXP011: marker-free SentencePiece compositional encoding vs whole-word BPE/Unigram.

Only authored synthetic forms. No causal language-model training or BPB claims.
Source, options and splits must be frozen before fitting.
"""
import argparse
from collections import Counter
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

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP / "compound_lattice"))
from fixture import make_fixture   # noqa: E402
sys.path.remove(str(EXP / "compound_lattice"))

FAMILIES = ("bpe", "unigram")
CAPS = (384, 512)
POLICIES = ("raw", "components")
SPLITS = ("validation", "test")
REPEAT = 8
RESERVED = "<|cmp|>"


def surface_parts(word: str, splitter: CompoundTokenizer) -> tuple[str, ...]:
    if not isinstance(word, str) or not word or "\n" in word or "\r" in word or RESERVED in word:
        raise ValueError("unsupported experiment input surface")
    analysis = splitter.analyze(word)[0]
    if not analysis.verify_round_trip():
        raise ValueError("presegmentation lost original bytes")
    parts = tuple(p.surface for p in analysis.pieces)
    if not parts or not all(parts) or "".join(parts).encode("utf-8") != word.encode("utf-8"):
        raise ValueError("invalid reversible segmentation")
    return parts


def training_text(rows, vocab: dict[str, int], splitter: CompoundTokenizer,
                  policy: str) -> tuple[str, dict]:
    if policy not in POLICIES:
        raise ValueError("invalid training policy")
    originals = [r.word for r in rows] * REPEAT + sorted(vocab)
    all_original_bytes = sum(len(w.encode("utf-8")) for w in originals)
    if policy == "raw":
        lines = originals
    else:
        lines = [p for word in originals for p in surface_parts(word, splitter)]
    text = "\n".join(lines) + "\n"
    if sum(len(w.encode("utf-8")) for w in lines) != all_original_bytes:
        raise ValueError("surface parts changed training bytes")
    return text, {"source_words": len(originals), "lines": len(lines),
                  "original_word_utf8_bytes": all_original_bytes,
                  "line_utf8_bytes": sum(len(w.encode("utf-8")) for w in lines),
                  "file_bytes_including_newlines": len(text.encode("utf-8")),
                  "extra_newline_bytes": len(lines)-len(originals)}


def options(family: str, cap: int, path: Path, prefix: Path) -> dict:
    if family not in FAMILIES or type(cap) is not int or cap not in CAPS:
        raise ValueError("invalid frozen SentencePiece arm")
    return {"input":str(path), "model_prefix":str(prefix),
            "model_type":family, "vocab_size":cap,
            "character_coverage":1.0, "byte_fallback":True,
            "hard_vocab_limit":False, "num_threads":2,
            "input_sentence_size":0, "shuffle_input_sentence":False,
            "normalization_rule_name":"identity", "add_dummy_prefix":False,
            "remove_extra_whitespaces":False, "split_by_whitespace":False,
            "bos_id":-1, "eos_id":-1, "pad_id":-1, "unk_id":0}


def encode_word(word: str, processor, splitter: CompoundTokenizer,
                mode: str) -> tuple[list[int], int]:
    if mode == "components":
        parts = surface_parts(word, splitter)
        encoded = [idx for part in parts for idx in processor.encode(part, out_type=int)]
        return encoded, len(parts)
    if mode == "whole":
        return processor.encode(word, out_type=int), 1
    raise ValueError("invalid inference mode")


def evaluate(rows, processor, splitter: CompoundTokenizer,
             family: str, cap: int, policy: str, mode: str, split: str) -> tuple[list[dict], dict]:
    output = []
    for row in rows:
        ids, n_parts = encode_word(row.word, processor, splitter, mode)
        decoded = processor.decode(ids)
        exact = decoded.encode("utf-8") == row.word.encode("utf-8")
        item = {"family":family, "cap":cap, "policy":policy, "mode":mode,
                "split":split, "source_id":row.source_id, "group":row.group,
                "word":row.word, "n_bytes":len(row.word.encode("utf-8")),
                "tokens":len(ids), "segments":n_parts,
                "unknown_tokens":sum(i == processor.unk_id() for i in ids),
                "round_trip":exact}
        if not ids:
            raise RuntimeError(f"empty ID stream for {row.source_id}")
        output.append(item)
    return output, summarise(output)


def summarise(records: list[dict]) -> dict:
    if not records:
        raise ValueError("no measurements")
    tokens = [r["tokens"] for r in records]
    bytes_total = sum(r["n_bytes"] for r in records)
    by_group = {}
    for group in sorted({r["group"] for r in records}):
        rows = [r for r in records if r["group"] == group]
        by_group[group] = {"n":len(rows), "tokens":sum(r["tokens"] for r in rows),
                           "roundtrips":sum(r["round_trip"] for r in rows),
                           "segments_total":sum(r["segments"] for r in rows)}
    return {"n":len(records), "tokens_total":sum(tokens),
            "tokens_per_word":statistics.mean(tokens),
            "median_tokens":statistics.median(tokens),
            "original_bytes":bytes_total,
            "bytes_per_token":bytes_total / sum(tokens),
            "roundtrips":sum(r["round_trip"] for r in records),
            "unknown_tokens":sum(r["unknown_tokens"] for r in records),
            "segments_total":sum(r["segments"] for r in records),
            "by_group":by_group}


def paired(left: list[dict], right: list[dict]) -> dict:
    l = {r["source_id"]:r for r in left}
    r = {row["source_id"]:row for row in right}
    if set(l) != set(r):
        raise ValueError("paired row IDs disagree")
    gains = losses = ties = delta = 0
    by_group = {}
    for key in sorted(l):
        x,y = l[key],r[key]
        diff = y["tokens"]-x["tokens"]
        gains += diff<0; losses += diff>0; ties += diff==0; delta += diff
        cell = by_group.setdefault(x["group"], {"n":0,"delta":0,"gains":0,"losses":0,"ties":0})
        cell["n"] += 1; cell["delta"] += diff
        cell["gains"] += diff<0; cell["losses"] += diff>0; cell["ties"] += diff==0
    return {"n":len(l),"left_tokens":sum(x["tokens"] for x in l.values()),
            "right_tokens":sum(x["tokens"] for x in r.values()),
            "right_minus_left":delta, "gains":gains, "losses":losses, "ties":ties,
            "by_group":by_group}


def run() -> dict:
    lexicon,splits = make_fixture()
    splitter = CompoundTokenizer(lexicon)
    fit_records = []
    per_row = []
    observations = {}
    with tempfile.TemporaryDirectory(prefix="tokenizer-exp011-") as dirname:
        folder = Path(dirname)
        for family in FAMILIES:
            for cap in CAPS:
                for policy in POLICIES:
                    text, training = training_text(splits["train"],lexicon,splitter,policy)
                    datafile=folder / f"train_{family}_{cap}_{policy}.txt"
                    datafile.write_text(text, encoding="utf-8")
                    prefix=folder / f"model_{family}_{cap}_{policy}"
                    conf=options(family,cap,datafile,prefix)
                    clock=time.perf_counter()
                    spm.SentencePieceTrainer.train(**conf)
                    seconds=time.perf_counter()-clock
                    path=prefix.with_suffix(".model")
                    model_bytes=path.read_bytes()
                    sp=spm.SentencePieceProcessor(model_file=str(path))
                    if sp.vocab_size()>cap:
                        raise ValueError("realized vocab exceeds requested cap")
                    mode="whole" if policy=="raw" else "components"
                    metrics={}
                    for split in SPLITS:
                        rows, aggregate=evaluate(splits[split],sp,splitter,
                                                family,cap,policy,mode,split)
                        per_row.extend(rows)
                        observations[family,cap,policy,mode,split]=rows
                        metrics[split]=aggregate
                        if policy=="components":
                            raw_rows, raw_aggregate=evaluate(splits[split],sp,splitter,
                                        family,cap,policy,"whole",split)
                            per_row.extend(raw_rows)
                            observations[family,cap,policy,"whole",split]=raw_rows
                            metrics[split+"_same_model_whole"]=raw_aggregate
                    fit_records.append({"family":family,"requested_cap":cap,"policy":policy,
                      "actual_vocab":sp.vocab_size(),
                      "model_sha256":hashlib.sha256(model_bytes).hexdigest(),
                      "source_text_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),
                      "training":training,"fit_seconds":seconds,
                      "trainer_options":{k:v for k,v in conf.items() if k not in ("input","model_prefix")},
                      "metrics":metrics})
    comparisons=[]
    for family in FAMILIES:
        for cap in CAPS:
            raw=observations[family,cap,"raw","whole","test"]
            composed=observations[family,cap,"components","components","test"]
            same_whole=observations[family,cap,"components","whole","test"]
            comparisons.append({"family":family,"requested_cap":cap,
                "different_training_policy":paired(raw,composed),
                "same_model_inference":paired(same_whole,composed)})
    return {"fits":fit_records,"per_row":per_row,"comparisons":comparisons,
            "sizes":{k:len(v) for k,v in splits.items()},
            "lexicon_size":len(lexicon)}


def main() -> None:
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
    root=HERE.parents[1]
    sourcefiles=[root/"src/tokenizer_engine/compounds.py",
                 EXP/"compound_lattice/fixture.py",Path(__file__)]
    source_sha={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sourcefiles}
    results=run()
    if source_sha!={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sourcefiles}:
        raise RuntimeError("frozen source changed during fit")
    receipt={"experiment":"011","synthetic_only":True,"source_commit":args.source_commit,
             "source_sha256":source_sha,"cpu_affinity":affinity,
             "python":platform.python_version(),"sentencepiece":spm.__version__,
             "families":list(FAMILIES),"requested_caps":list(CAPS),"policies":list(POLICIES),
             **results}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x",encoding="utf-8") as file:
        json.dump(receipt,file,sort_keys=True,ensure_ascii=False,allow_nan=False)
        file.write("\n")
    print(json.dumps(results["comparisons"],ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
