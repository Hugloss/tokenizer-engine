"""EXP039 exact source-constructor benchmark; no default edits.

Run on the actual repository checkout using
  PYTHONPATH=src:. PYTHONHASHSEED=0|123 python experiments/ordinal_utf8_offsets/benchmark.py
Prints one complete receipt per run. Do not select or drop observations.
"""
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from experiments.ordinal_utf8_offsets.candidate import from_ordinal_widths
from experiments.utf8_offset_reuse.benchmark import (
    canonical, fixed_cases, pin_two, sha, source_record,
)
from tokenizer_engine.sense_router import ContextDocument

ROOT = Path(__file__).resolve().parents[2]
SEEDS = ("0", "123")
ARMS = ("original", "ordinal")
ROUNDS = 9


def check_parity(text):
    legacy = ContextDocument.from_text(text)
    ordinal = from_ordinal_widths(text)
    a, b = source_record(legacy), source_record(ordinal)
    if a != b:
        raise AssertionError("complete original field parity failed")
    if len(legacy.byte_offsets) != len(text) + 1:
        raise AssertionError("wrong number of original byte boundaries")
    offset = 0
    for i, ch in enumerate(text):
        if ordinal.byte_offsets[i] != offset:
            raise AssertionError(f"UTF-8 position mismatch at codepoint {i}")
        offset += len(ch.encode("utf-8", errors="strict"))
    if ordinal.byte_offsets[-1] != offset:
        raise AssertionError("terminal UTF-8 coordinate mismatch")
    for surface in ("bilade", "åsa", "strasse", "東京"):
        if legacy.mentions(surface) != ordinal.mentions(surface):
            raise AssertionError("surface index or mention behavior mismatch")
    return sha(a)


def paired(arms):
    def compact(doc):
        return (doc.sha256, len(doc.words), doc.byte_offsets[-1],
                len(doc.surface_index))
    arms_expected = compact(arms["original"]())
    for _ in range(3):
        if compact(arms["original"]()) != arms_expected or compact(arms["ordinal"]()) != arms_expected:
            raise AssertionError("warm-up mismatch")
    raw = {name: [] for name in ARMS}
    was_gc = gc.isenabled()
    gc.disable()
    try:
        for i in range(ROUNDS):
            for name in (ARMS if i % 2 == 0 else ARMS[::-1]):
                t0 = time.perf_counter_ns()
                doc = arms[name]()
                elapsed = time.perf_counter_ns() - t0
                raw[name].append(elapsed)
                if compact(doc) != compact(arms_expected):
                    raise AssertionError("timed output differs")
    finally:
        if was_gc:
            gc.enable()
    medians = {arm: statistics.median(raw[arm]) for arm in ARMS}
    return {
        "raw_ns": raw,
        "median_ns": medians,
        "original_over_ordinal": medians["original"] / medians["ordinal"],
    }


def execute():
    cpus = pin_two()
    seed = os.environ.get("PYTHONHASHSEED")
    if seed not in SEEDS:
        raise RuntimeError("hashseed must be 0 or 123")
    cases = fixed_cases()
    references = {
        name: {
            "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "codepoints": len(text),
            "document_digest": check_parity(text),
        }
        for name, text in cases.items()
    }
    runs = {}
    for name, source in cases.items():
        # Create both operations outside timed sections; same immutable source.
        arms = {
            "original": lambda text=source: ContextDocument.from_text(text),
            "ordinal": lambda text=source: from_ordinal_widths(text),
        }
        runs[name] = paired(arms)
    paths = (
        "experiments/ordinal_utf8_offsets/candidate.py",
        "experiments/ordinal_utf8_offsets/benchmark.py",
        "experiments/utf8_offset_reuse/benchmark.py",
        "src/tokenizer_engine/sense_router.py",
        "src/tokenizer_engine/sense_fusion.py",
    )
    receipt = {
        "study": "EXP039",
        "protocol": 1,
        "checkout": os.environ.get("GITHUB_SHA", "unverified-local"),
        "python": platform.python_version(),
        "hashseed": seed,
        "cpus": list(cpus),
        "sources_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in paths
        },
        "fixture_sha256": sha(cases),
        "cases": references,
        "runs": runs,
    }
    receipt["raw_timing_sha256"] = sha({
        name: item["raw_ns"] for name, item in runs.items()
    })
    return receipt


if __name__ == "__main__":
    print("EXP039_RECEIPT_JSON=" + canonical(execute()).decode("utf-8"), flush=True)
