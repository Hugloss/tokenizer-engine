"""EXP047 independent short/medium/long complete constructor crossover.

Canonical run:
  PYTHONPATH=src:. PYTHONHASHSEED=0|123 python experiments/source_offset_crossover/benchmark.py
No external datasets, language models or source-language gold labels.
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
    canonical, pin_two, sha, source_record,
)
from tokenizer_engine.sense_router import ContextDocument

ROOT = Path(__file__).resolve().parents[2]
SEEDS = ("0", "123")
ARMS = ("original", "ordinal")
ROUNDS = 9


def new_source_cases():
    # Entirely separately authored after EXP040; fixed by PROTOCOL_047.md.
    return {
        "empty": ("", 4000),
        "single_ascii": ("a", 4000),
        "short_swedish": ("Åsa bilade ner till Europa.", 800),
        "short_multibyte": ("🐎 東京 русский Åsa.", 800),
        "medium_ascii": (
            "The quiet runner walks the road to the stable. " * 8, 150
        ),
        "medium_mixed": (
            "Åsa såg 🐎 nära 東京 och hörde русский på vägen. " * 15, 150
        ),
        "long_ascii": (
            "The runner and the mechanic describe a road and a workshop at dawn. "
            * 220, 10
        ),
        "long_mixed": (
            "Åsa bilade upp källargolvet och reste sedan till 東京 med 🐎 och 🚀. "
            * 180, 10
        ),
    }


def frozen_length_class(case, text):
    n = len(text)
    if case.startswith(("empty", "single", "short")):
        if n > 128:
            raise AssertionError("short control is not short")
        return "short"
    if case.startswith("medium"):
        if not 128 < n <= 2048:
            raise AssertionError("medium control length drift")
        return "medium"
    if case.startswith("long"):
        if n <= 4096:
            raise AssertionError("long control is too small")
        return "long"
    raise AssertionError("unrecognized frozen cohort")


def full_parity(text):
    legacy = ContextDocument.from_text(text)
    ordinal = from_ordinal_widths(text)
    old, new = source_record(legacy), source_record(ordinal)
    if old != new or legacy != ordinal or ordinal.text != text:
        raise AssertionError("complete original ContextDocument parity differs")
    pos = 0
    for i, char in enumerate(text):
        if ordinal.byte_offsets[i] != pos:
            raise AssertionError(f"independent Unicode coordinate mismatch at {i}")
        pos += len(char.encode("utf-8", errors="strict"))
    if ordinal.byte_offsets[-1] != pos:
        raise AssertionError("terminal UTF-8 byte position differs")
    for surface in ("a", "bilade", "åsa", "東京", "русский"):
        if legacy.mentions(surface) != ordinal.mentions(surface):
            raise AssertionError("public source index/mentions differs")
    return sha(old), len(legacy.words)


def _same_work(fn, text, n):
    # All repeated constructor calls are independent: no cache/index reuse.
    total = 0
    for _ in range(n):
        document = fn(text)
        total += len(document.words) + document.byte_offsets[-1] + len(document.surface_index)
    return total


def paired(text, repetitions):
    functions = {
        "original": ContextDocument.from_text,
        "ordinal": from_ordinal_widths,
    }
    reference = _same_work(functions["original"], text, repetitions)
    for _ in range(3):
        for name in ARMS:
            if _same_work(functions[name], text, repetitions) != reference:
                raise AssertionError("warm-up original-value mismatch")
    raw = {name: [] for name in ARMS}
    was_gc = gc.isenabled()
    gc.disable()
    try:
        for i in range(ROUNDS):
            for name in (ARMS if i % 2 == 0 else ARMS[::-1]):
                t0 = time.perf_counter_ns()
                observed = _same_work(functions[name], text, repetitions)
                dt = time.perf_counter_ns() - t0
                raw[name].append(dt)
                if observed != reference:
                    raise AssertionError("timed complete-output checksum mismatch")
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
        raise RuntimeError("require exact frozen hash seeds 0 or 123")
    cases = new_source_cases()
    references = {}
    for name, (text, repetitions) in cases.items():
        cls = frozen_length_class(name, text)
        digest, nwords = full_parity(text)
        references[name] = {
            "class": cls,
            "repetitions": repetitions,
            "codepoints": len(text),
            "words": nwords,
            "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "document_sha256": digest,
        }
    runs = {name: paired(text, repetitions)
            for name, (text, repetitions) in cases.items()}
    paths = (
        "experiments/source_offset_crossover/benchmark.py",
        "experiments/ordinal_utf8_offsets/candidate.py",
        "src/tokenizer_engine/sense_router.py",
        "src/tokenizer_engine/sense_fusion.py",
    )
    receipt = {
        "study": "EXP047",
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
        name: row["raw_ns"] for name, row in runs.items()
    })
    return receipt


if __name__ == "__main__":
    print("EXP047_RECEIPT_JSON=" + canonical(execute()).decode("utf-8"),
          flush=True)
