"""EXP031: original-source matched 3-arm 2-CPU lexical preparation benchmark.

Two-pass and one-pass perform IDENTICAL caller-visible work. A separate
original snapshot-only control is intentionally less functional.
No real publisher text, model training, global cache or source normalization.
"""

from dataclasses import asdict
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer
from tokenizer_engine.streaming_prepared import prepare_streaming_compound
from tokenizer_engine.compound_snapshot import prepare_compound


BASELINE = "41a63b7d633f026ec01214b80daa6ed924a62552"
FROZEN_FIXTURE = "7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8"
SOURCES = {
    "original_compounds": "src/tokenizer_engine/compounds.py",
    "streaming_compounds": "src/tokenizer_engine/streaming_compounds.py",
    "snapshot": "src/tokenizer_engine/compound_snapshot.py",
    "adaptive_compounds": "src/tokenizer_engine/adaptive_compounds.py",
    "adaptive_prepared_refactored": "src/tokenizer_engine/adaptive_prepared.py",
    "new_shared_factory": "src/tokenizer_engine/prepared_from_analyses.py",
    "new_streaming_prepared": "src/tokenizer_engine/streaming_prepared.py",
}


def frozen_fixture():
    p = (Path(__file__).resolve().parents[1]
         / "lexeme_weight_reuse" / "benchmark.py")
    spec = importlib.util.spec_from_file_location("exp031_frozen_fixture", p)
    if spec is None or spec.loader is None:
        raise RuntimeError("Missing original authored source fixture")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    original = m.scenarios()
    canonical = json.dumps([
        [name, lexicon, words, operation, top_k, max_parts]
        for name, lexicon, words, operation, top_k, max_parts in original
    ], sort_keys=True, ensure_ascii=False).encode("utf-8")
    sha = hashlib.sha256(canonical).hexdigest()
    if sha != FROZEN_FIXTURE:
        raise RuntimeError("Frozen historical EXP026 fixture changed")
    return m, original


def workloads():
    _, original = frozen_fixture()
    sparse = tuple(dict.fromkeys(original[0][2]))[:20]
    dense = tuple("a"*length for length in (12,16,20))
    unicode_words = tuple(dict.fromkeys(original[2][2]))[:16]
    unknown = tuple(dict.fromkeys(original[3][2]))[:16]
    return (
        ("sparse_compound", original[0][1], sparse, 4, 3),
        ("dense_compound", original[1][1], dense, 6, 2),
        ("unicode_compound", original[2][1], unicode_words, 4, 3),
        ("unknown_compound", original[3][1], unknown, 4, 3),
    )


def cohort_sha(grid):
    raw = json.dumps([
        [name, vocab, words, max_parts, repetitions]
        for name,vocab,words,max_parts,repetitions in grid
    ],sort_keys=True,ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def source_sha():
    out = {}
    for key,path in SOURCES.items():
        raw = Path(path).read_bytes()
        if key in ("original_compounds", "streaming_compounds",
                   "snapshot", "adaptive_compounds"):
            original = subprocess.check_output(
                ["git","show",f"{BASELINE}:{path}"]
            )
            if raw != original:
                raise RuntimeError(f"Original source {key} modified")
        out[key] = hashlib.sha256(raw).hexdigest()
    return out


class CountedStreaming(StreamingCompoundTokenizer):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.calls = 0

    def _edges(self,word,pos):
        self.calls += 1
        return super()._edges(word,pos)


def callback_controls(vocab, words, max_parts):
    observed = {"two_pass":0,"one_pass":0,"snapshot_only":0}
    exact = 0
    for word in sorted(set(words)):
        t = CountedStreaming(vocab, max_parts=max_parts)
        t.calls = 0
        evidence = t.analyze_with_evidence(word,top_k=16)
        snapshot = prepare_compound(t,word)
        count = t.calls
        if count != 2 * len(word):
            raise AssertionError(f"Two-pass source count changed: {word!r}: {count}")
        observed["two_pass"] += count
        t.calls=0
        reused=prepare_streaming_compound(t,word)
        if t.calls != len(word):
            raise AssertionError(f"One-pass source count changed: {word!r}")
        observed["one_pass"] += t.calls
        if reused.evidence != evidence or reused.snapshot != snapshot:
            raise AssertionError(f"Unequal full source/decision evidence: {word!r}")
        original=prepare_compound(CompoundTokenizer(vocab,max_parts=max_parts),word)
        if reused.snapshot != original:
            raise AssertionError(f"Historical default diverged: {word!r}")
        t.calls=0
        only=prepare_compound(t,word)
        if t.calls != len(word) or only != snapshot:
            raise AssertionError(f"Original one-scan restricted control changed: {word!r}")
        observed["snapshot_only"]+=t.calls
        for k in (1,3,8,16):
            if (reused.analysis_top_k(k) != original.analysis_top_k(k)
                    or reused.decision_top_k(k) != original.decision_top_k(k)):
                raise AssertionError(f"Historical k-prefix diverged: {word!r} k={k}")
            exact += 2
    return {"full_decision_and_slice_equalities":exact,
            "unique_words":len(set(words)),"source_callback_counts":observed}


def run_arm(t,words,repetitions,arm):
    start = time.perf_counter_ns()
    for _ in range(repetitions):
        for word in words:
            if arm == "two_pass":
                t.analyze_with_evidence(word,top_k=16)
                prepare_compound(t,word)
            elif arm == "one_pass":
                prepare_streaming_compound(t,word)
            elif arm == "snapshot_only":
                prepare_compound(t,word)
            else:
                raise ValueError("Unknown frozen benchmark arm")
    return time.perf_counter_ns() - start


def run():
    helpers,_ = frozen_fixture()
    cores = helpers.configure_affinity()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("EXP031 requires PYTHONHASHSEED=0")
    grid = workloads()
    receipt = {
        "study":"EXP031",
        "baseline_commit":BASELINE,
        "candidate_commit":subprocess.check_output(
            ["git","rev-parse","HEAD"],text=True
        ).strip(),
        "source_sha256":source_sha(),
        "historical_fixture_sha256":FROZEN_FIXTURE,
        "selected_cohort_sha256":cohort_sha(grid),
        "hash_seed":"0", "python":sys.version.split()[0],
        "affinity_cores":cores,"rounds":9,
        "scenarios":[],
    }
    arms=["two_pass","one_pass","snapshot_only"]
    for name,vocab,words,max_parts,repeats in grid:
        checks=callback_controls(vocab,words,max_parts)
        t = StreamingCompoundTokenizer(vocab,max_parts=max_parts)
        for key in arms:
            run_arm(t,words,1,key)
        triplets=[]
        for i in range(9):
            rotated=arms[i%3:]+arms[:i%3]
            sample={}
            for key in rotated:
                sample[key]=run_arm(t,words,repeats,key)
            triplets.append({key+"_ns":sample[key] for key in arms})
        medians={key:statistics.median(s[key+"_ns"] for s in triplets)
                 for key in arms}
        receipt["scenarios"].append({
            "name":name,"words":len(words),"unique_words":len(set(words)),
            "lexemes":len(vocab),"max_parts":max_parts,"repetitions":repeats,
            "checks":checks,"timing_triplets_ns":triplets,
            **{key+"_median_ns":medians[key] for key in arms},
            "source_reuse_speedup":medians["two_pass"]/medians["one_pass"],
            "one_pass_vs_snapshot_only":medians["snapshot_only"]/medians["one_pass"],
        })
    receipt["all_exact_cases"]=sum(
        s["checks"]["full_decision_and_slice_equalities"]
        for s in receipt["scenarios"]
    )
    receipt["all_original_timing_samples"]=4*9*3
    receipt["all_saved_callbacks"]=sum(
        s["checks"]["source_callback_counts"]["two_pass"]-
        s["checks"]["source_callback_counts"]["one_pass"]
        for s in receipt["scenarios"]
    )
    receipt["passes_frozen_reuse_guard"]=all(
        s["source_reuse_speedup"]>=1.05 for s in receipt["scenarios"]
    )
    print("EXP031_RECEIPT_BEGIN")
    print(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2))
    print("EXP031_RECEIPT_END")
    return receipt


if __name__=="__main__":
    run()
