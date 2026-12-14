"""EXP043: exact-source batch codec routing with real SentencePiece BPE.

Usage: PYTHONHASHSEED=0|123 PYTHONPATH=src:. python .../benchmark.py
No external dataset; all model training forms are independently authored.
All original timing samples are emitted unfiltered in one JSON receipt.
"""

import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import tempfile
import time

import sentencepiece as spm

from tokenizer_engine.compiled_route_batch import (
    compile_streaming_route_batch,
)
from tokenizer_engine.compiled_route_depths import compile_route_depths
from tokenizer_engine.streaming_batch import prepare_streaming_batch
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer


ROOT=Path(__file__).resolve().parents[2]
SEEDS=("0","123")
ROUNDS=7
DEPTHS=(1,3,8,16)
SOURCES=(
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/streaming_compounds.py",
    "src/tokenizer_engine/streaming_batch.py",
    "src/tokenizer_engine/streaming_prepared.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/compiled_route_depths.py",
    "src/tokenizer_engine/compiled_route_batch.py",
    "experiments/streaming_batch_reuse/benchmark.py",
    "experiments/marker_free_compounds/benchmark.py",
    "experiments/batch_codec_routes/benchmark.py",
)


def canonical(obj):
    return json.dumps(
        obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),
        allow_nan=False,
    ).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def frozen_workloads():
    path=ROOT/"experiments/streaming_batch_reuse/benchmark.py"
    spec=importlib.util.spec_from_file_location("_exp033_fixture",path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows=module.workloads()
    assert len(rows)==5
    assert tuple(row[0] for row in rows)==(
        "sparse_repeat","dense_repeat","unicode_repeat",
        "unknown_repeat","unique_control",
    )
    return rows


def training_text(rows):
    vocabulary=set()
    words=set()
    for _,vocab,items,_ in rows:
        vocabulary.update(vocab)
        words.update(items)
    words.update(vocabulary)
    # Repeated, independently authored synthetic text for robust
    # byte-fallback BPE vocabulary admission, not an external corpus.
    ordered=tuple(sorted(words))
    return "\n".join(
        list(ordered)*12
        + [f"skog {word} väg" for word in ordered]
        + [f"bilade ner genom fiktiv{i:04d} skogsväg" for i in range(64)]
    )+"\n"


def train_bpe(rows,tmpdir):
    text=training_text(rows)
    infile=Path(tmpdir)/"train.txt"
    infile.write_text(text,encoding="utf-8")
    prefix=Path(tmpdir)/"exp043_bpe"
    spec=importlib.util.spec_from_file_location(
        "_exp011_reference",ROOT/"experiments/marker_free_compounds/benchmark.py"
    )
    # Use the known exact-byte frozen EXP011 trainer options rather
    # than invent defaults or train on an external publisher source.
    reference=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reference)
    opts=reference.options("bpe",512,infile,prefix)
    spm.SentencePieceTrainer.train(**opts)
    model=prefix.with_suffix(".model")
    processor=spm.SentencePieceProcessor(model_file=str(model))
    metadata={
        "family":"sentencepiece_bpe",
        "library_version":spm.__version__,
        "training_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "model_sha256":hashlib.sha256(model.read_bytes()).hexdigest(),
        "realized_vocabulary":processor.vocab_size(),
        "trainer_options":{key:value for key,value in opts.items()
                           if key not in ("input","model_prefix")},
    }
    return processor,metadata


class CountCodec:
    def __init__(self,encode,decode):
        self._encode=encode
        self._decode=decode
        self.encoder_calls=0
        self.decoder_calls=0

    def encode(self,text):
        self.encoder_calls+=1
        return self._encode(text)

    def decode(self,ids):
        self.decoder_calls+=1
        return self._decode(ids)


def byte_encode(word):
    return [1000+value for value in word.encode("utf-8")]


def byte_decode(ids):
    return bytes(x-1000 for x in ids).decode("utf-8")


def arm_a(tokenizer,words,codec):
    prepared=prepare_streaming_batch(tokenizer,words)
    plans=tuple(
        compile_route_depths(
            prepared.at(i).snapshot,codec.encode,codec.decode,
            depths=DEPTHS,
        )
        for i in range(len(words))
    )
    return tuple(tuple(plan.route(k) for k in DEPTHS) for plan in plans)


def arm_b(tokenizer,words,codec):
    prepared=prepare_streaming_batch(tokenizer,words)
    plan=compile_streaming_route_batch(
        prepared,codec.encode,codec.decode,
        depths=DEPTHS,
    )
    # This replays routes in original occurrence order without callbacks.
    return tuple(
        tuple(plan.route_at(i,k) for k in DEPTHS)
        for i in range(len(words))
    )


def two_cpus():
    if not hasattr(os,"sched_getaffinity") or not hasattr(os,"sched_setaffinity"):
        raise RuntimeError("CPU-affinity controls missing")
    available=sorted(os.sched_getaffinity(0))
    if len(available)<2:
        raise RuntimeError("Two CPU cores unavailable")
    cpus=tuple(available[:2])
    os.sched_setaffinity(0,set(cpus))
    if len(os.sched_getaffinity(0))!=2:
        raise RuntimeError("Failed to pin exactly two cores")
    return cpus


def execute():
    seed=os.environ.get("PYTHONHASHSEED")
    if seed not in SEEDS:
        raise RuntimeError("Frozen experiment needs PYTHONHASHSEED=0 or 123")
    cpus=two_cpus()
    rows=frozen_workloads()
    with tempfile.TemporaryDirectory() as tmp:
        processor,model=train_bpe(rows,tmp)
        codec_arms=(
            ("byte",byte_encode,byte_decode),
            ("sentencepiece_bpe",
             lambda t:processor.encode(t,out_type=int),
             lambda ids:processor.decode(ids)),
        )
        for _,_,words,_ in rows:
            for word in set(words):
                for _,enc,dec in codec_arms:
                    original=word.encode("utf-8")
                    if dec(enc(word)).encode("utf-8")!=original:
                        raise AssertionError(
                            "Codec did not roundtrip an original authored source"
                        )
        receipt={
            "study":"EXP043","protocol":1,
            "checkout":os.environ.get("GITHUB_SHA","unverified-local"),
            "python":platform.python_version(),"hashseed":seed,
            "cpu_affinity":list(cpus),"rounds":ROUNDS,
            "depths":list(DEPTHS),
            "dataset_sha256":sha([
                (name,sorted(vocab.items()),words,max_parts)
                for name,vocab,words,max_parts in rows
            ]),
            "source_sha256":{
                path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
                for path in SOURCES
            },
            "sentencepiece_model":model,
            "scenarios":[],
        }
        for codec_name,enc,dec in codec_arms:
            for name,vocab,words,max_parts in rows:
                tokenizer=StreamingCompoundTokenizer(vocab,max_parts=max_parts)
                ref_codec=CountCodec(enc,dec)
                expected=arm_a(tokenizer,words,ref_codec)
                original_encode,original_decode=(
                    ref_codec.encoder_calls,ref_codec.decoder_calls)
                opt_codec=CountCodec(enc,dec)
                got=arm_b(tokenizer,words,opt_codec)
                optimized_encode,optimized_decode=(
                    opt_codec.encoder_calls,opt_codec.decoder_calls)
                if got!=expected:
                    raise AssertionError(
                        f"{codec_name}/{name}: changed original public route"
                    )
                if any(route.word!=word for word,routes in zip(words,got)
                       for route in routes):
                    raise AssertionError("Original source word changed")
                for _ in range(3):
                    a=arm_a(tokenizer,words,CountCodec(enc,dec))
                    b=arm_b(tokenizer,words,CountCodec(enc,dec))
                    if a!=b:
                        raise AssertionError("Warmup had unequal codec routes")
                raw={"baseline_ns":[],"reuse_ns":[]}
                was_gc=gc.isenabled()
                gc.disable()
                try:
                    for round_id in range(ROUNDS):
                        arms=(("baseline_ns",arm_a),("reuse_ns",arm_b))
                        if round_id%2:
                            arms=arms[::-1]
                        for label,fn in arms:
                            codec=CountCodec(enc,dec)
                            start=time.perf_counter_ns()
                            result=fn(tokenizer,words,codec)
                            elapsed=time.perf_counter_ns()-start
                            raw[label].append(elapsed)
                            if result!=expected:
                                raise AssertionError(
                                    f"{codec_name}/{name}: timed route mismatch"
                                )
                            goal=(original_encode,original_decode) if (
                                label=="baseline_ns") else (
                                optimized_encode,optimized_decode)
                            if (codec.encoder_calls,codec.decoder_calls)!=goal:
                                raise AssertionError(
                                    f"{codec_name}/{name}: physical codec callback count drift"
                                )
                finally:
                    if was_gc:
                        gc.enable()
                medians={k:statistics.median(v) for k,v in raw.items()}
                receipt["scenarios"].append({
                    "codec":codec_name,"name":name,
                    "unique_words":len(set(words)),
                    "occurrences":len(words),
                    "max_parts":max_parts,
                    "full_public_equalities":len(words)*len(DEPTHS),
                    "baseline_encoder_calls":original_encode,
                    "reuse_encoder_calls":optimized_encode,
                    "baseline_decoder_calls":original_decode,
                    "reuse_decoder_calls":optimized_decode,
                    "full_route_sha256":hashlib.sha256(
                        repr(expected).encode("utf-8")
                    ).hexdigest(),
                    "raw_ns":raw,"median_ns":medians,
                    "cold_speedup":medians["baseline_ns"]/medians["reuse_ns"],
                })
        receipt["all_raw_timing_samples"]=sum(
            sum(len(obs) for obs in s["raw_ns"].values())
            for s in receipt["scenarios"]
        )
        receipt["all_full_route_equalities"]=sum(
            s["full_public_equalities"] for s in receipt["scenarios"]
        )
        receipt["passes_frozen_repeated_guard"]=all(
            row["cold_speedup"]>=1.05
            and row["reuse_encoder_calls"]<row["baseline_encoder_calls"]
            and row["reuse_decoder_calls"]<row["baseline_decoder_calls"]
            for row in receipt["scenarios"] if row["name"]!="unique_control"
        )
        receipt["raw_timing_sha256"]=sha({
            f'{s["codec"]}/{s["name"]}':s["raw_ns"]
            for s in receipt["scenarios"]
        })
        return receipt


if __name__=="__main__":
    data=execute()
    print("EXP043_RECEIPT_JSON="+canonical(data).decode("utf-8"),flush=True)
    for row in data["scenarios"]:
        print(f'{row["codec"]}/{row["name"]}: {row["cold_speedup"]:.4f}x')
    print("Frozen repeated guard:",data["passes_frozen_repeated_guard"])
