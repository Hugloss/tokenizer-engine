"""EXP026 exact-original two-core paired synthetic component benchmark.

Run from repository root with PYTHONHASHSEED=0, full git history available.
The original implementation is loaded from pinned git bytes: no copy of
baseline code is altered or inferred. All negative cases are emitted.
"""

import dataclasses
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
import types

from tokenizer_engine.compounds import CompoundTokenizer

BASELINE = "73fd300d64226094a8ff850f3235cc982336c2a8"
SOURCE = "src/tokenizer_engine/compounds.py"


def original():
    source = subprocess.check_output(
        ["git", "show", f"{BASELINE}:{SOURCE}"], text=True
    )
    module_name = "exp026_frozen_baseline_compounds"
    module = types.ModuleType(module_name)
    sys.modules[module_name] = module
    exec(compile(source, module_name, "exec"), module.__dict__)
    return module.CompoundTokenizer, source


def scenarios():
    lexemes = {
        "skog": 20, "snö": 13, "arbete": 36, "hund": 18,
        "väg": 31, "färg": 19, "hus": 25, "plats": 48,
        "linje": 17, "nät": 21, "telefon": 3, "tele": 50, "fon": 50,
    }
    starts = ("skog", "snö", "arbete", "hund", "färg")
    ends = ("väg", "hus", "plats", "linje", "nät")
    sparse = tuple(
        [a + b for a in starts for b in ends]
        + [a + "s" + b for a in starts for b in ends]
        + ["arbets" + b for b in ends]
        + ["telefon", "tele", "nonexistent", "", "🐎"]
    ) * 5
    dense_vocab = {"a" * i: i + 1 for i in range(2, 11)}
    dense_words = tuple("a" * i for i in (12, 14, 16, 18, 20, 22, 24)) * 5
    unicode_vocab = {
        "snö": 40, "väg": 20, "åker": 15, "hus": 25, "blå": 30,
        "bär": 23, "färg": 18, "väder": 10, "källare": 40,
        "golv": 21, "fönster": 12,
    }
    unicode_words = tuple(
        a + b for a in ("snö", "åker", "blå", "bär", "källare")
        for b in ("väg", "hus", "färg", "golv", "fönster")
    ) * 8 + ("å\x00🐎", "ཨོཾ", "källargolv", "snösväg") * 4
    unknown = tuple(f"zx{i:04d}çy" for i in range(40)) * 8
    cold_vocab = {f"lexeme{i:04d}": (i % 173) + 1 for i in range(600)}
    return (
        ("sparse_decide", lexemes, sparse, "decide", 1, 4),
        ("dense_decide", dense_vocab, dense_words, "decide", 3, 6),
        ("unicode_analyze", unicode_vocab, unicode_words, "analyze", 16, 4),
        ("unknown_decide", {"skog": 20, "hus": 20}, unknown, "decide", 1, 4),
        ("cold_construct", cold_vocab, ("lexeme0001lexeme0002",), "construct", 1, 4),
    )


def configure_affinity():
    if not hasattr(os, "sched_getaffinity") or not hasattr(os, "sched_setaffinity"):
        raise RuntimeError("two-core benchmark requires Linux CPU affinity")
    allowed = sorted(os.sched_getaffinity(0))
    if len(allowed) < 2:
        raise RuntimeError("at least two allowed CPU cores are required")
    cores = allowed[:2]
    os.sched_setaffinity(0, set(cores))
    assert tuple(sorted(os.sched_getaffinity(0))) == tuple(cores)
    return cores


def compare_exact(baseline, candidate, vocab, words, max_parts):
    old = baseline(vocab, max_parts=max_parts)
    new = candidate(vocab, max_parts=max_parts)
    total = 0
    for word in sorted(set(words)):
        for top_k in (1, 3, 8, 16):
            for method in ("analyze", "decide"):
                expected = dataclasses.asdict(
                    getattr(old, method)(word, top_k=top_k)
                ) if method == "decide" else [
                    dataclasses.asdict(x) for x in old.analyze(word, top_k=top_k)
                ]
                observed = dataclasses.asdict(
                    getattr(new, method)(word, top_k=top_k)
                ) if method == "decide" else [
                    dataclasses.asdict(x) for x in new.analyze(word, top_k=top_k)
                ]
                if expected != observed:
                    raise AssertionError(f"baseline mismatch: {word!r} {top_k} {method}")
                total += 1
    return total


def time_one(cls, vocab, words, operation, top_k, max_parts, repetitions):
    if operation == "construct":
        start = time.perf_counter_ns()
        for _ in range(repetitions):
            cls(vocab, max_parts=max_parts)
        return time.perf_counter_ns() - start
    splitter = cls(vocab, max_parts=max_parts)
    method = getattr(splitter, operation)
    start = time.perf_counter_ns()
    for _ in range(repetitions):
        for word in words:
            method(word, top_k=top_k)
    return time.perf_counter_ns() - start


def run():
    cores = configure_affinity()
    baseline, old_source = original()
    candidate_source = Path(SOURCE).read_text(encoding="utf-8")
    grid = scenarios()
    fixture = json.dumps([
        [name, vocab, words, method, k, max_parts]
        for name, vocab, words, method, k, max_parts in grid
    ], sort_keys=True, ensure_ascii=False).encode("utf-8")
    receipt = {
        "study": "EXP026", "baseline_commit": BASELINE,
        "candidate_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "baseline_sha256": hashlib.sha256(old_source.encode()).hexdigest(),
        "candidate_sha256": hashlib.sha256(candidate_source.encode()).hexdigest(),
        "fixture_sha256": hashlib.sha256(fixture).hexdigest(),
        "python": sys.version.split()[0], "hash_seed": os.environ.get("PYTHONHASHSEED"),
        "affinity_cores": cores, "rounds": 9,
        "scenarios": [],
    }
    if receipt["hash_seed"] != "0":
        raise RuntimeError("set PYTHONHASHSEED=0 for comparable benchmark")
    for name, vocab, words, operation, top_k, max_parts in grid:
        parity = compare_exact(baseline, CompoundTokenizer, vocab, words, max_parts)
        repetitions = 4 if name == "dense_decide" else 10
        if name == "cold_construct":
            repetitions = 4
        # Both implementations get the same unmeasured warmup work.
        time_one(baseline, vocab, words, operation, top_k, max_parts, 1)
        time_one(CompoundTokenizer, vocab, words, operation, top_k, max_parts, 1)
        pairs = []
        for i in range(9):
            order = (("old", baseline), ("new", CompoundTokenizer))
            if i % 2:
                order = tuple(reversed(order))
            result = {}
            for key, cls in order:
                result[key] = time_one(
                    cls, vocab, words, operation, top_k, max_parts, repetitions
                )
            pairs.append({"baseline_ns": result["old"],
                          "candidate_ns": result["new"]})
        old_median = statistics.median(x["baseline_ns"] for x in pairs)
        new_median = statistics.median(x["candidate_ns"] for x in pairs)
        receipt["scenarios"].append({
            "name": name, "operation": operation, "top_k": top_k,
            "words": len(words), "unique_words": len(set(words)),
            "lexemes": len(vocab), "max_parts": max_parts,
            "repetitions": repetitions, "exact_parity_cases": parity,
            "timing_pairs_ns": pairs, "baseline_median_ns": old_median,
            "candidate_median_ns": new_median,
            "speedup": old_median / new_median,
        })
    print("EXP026_RECEIPT_BEGIN")
    print(json.dumps(receipt, sort_keys=True, ensure_ascii=False, indent=2))
    print("EXP026_RECEIPT_END")
    return receipt


if __name__ == "__main__":
    run()
