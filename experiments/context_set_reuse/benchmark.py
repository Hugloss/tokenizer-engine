"""EXP032 frozen nine-pair synthetic performance and exact parity receipt.

Run: PYTHONHASHSEED=0 PYTHONPATH=src:. python experiments/context_set_reuse/benchmark.py
No external dataset, private source, trained model or network dependency.
"""
import gc
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import time

from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.context_sets import (
    compare_compiled_contexts, compile_context_sets,
)
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument


SEED = 142032
REPEATS = 9
LEFT = ("Åsa", "skog", "snö", "väg", "🐎", "bok", "träd", "stål")
RIGHT = ("Europa", "källargolvet", "upp", "hem", "🐎", "snö", "väg", "bok")
TEXTS = tuple(f"{left} bilade till {right} 🐎."
              for left, right in product(LEFT, RIGHT))
PAIRS = tuple((i % 64, (17*i + 11) % 64) for i in range(256))
ROOT = Path(__file__).resolve().parents[2]


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def pin_two_cpus():
    if not hasattr(os, "sched_getaffinity") or not hasattr(os, "sched_setaffinity"):
        raise RuntimeError("two-CPU affinity unavailable; performance invalid")
    allowed = sorted(os.sched_getaffinity(0))
    if len(allowed) < 2:
        raise RuntimeError("fewer than two CPUs available")
    requested = tuple(allowed[:2])
    os.sched_setaffinity(0, set(requested))
    if set(os.sched_getaffinity(0)) != set(requested):
        raise RuntimeError("CPU affinity control failed")
    return requested


def make_prepared():
    prepared = []
    for text in TEXTS:
        doc = ContextDocument.from_text(text)
        start = text.index("bilade")
        prepared.append(prepare_mention_context(
            doc, TextSpan(start, start + len("bilade"), "bilade")))
    return tuple(prepared)


def independent_jaccard(a, b):
    left, right = set(a), set(b)
    return len(left & right)/len(left | right) if left or right else 0.0


def independent(a, b):
    return (
        independent_jaccard(a.full_tokens, b.full_tokens),
        independent_jaccard(a.window_tokens, b.window_tokens),
        float(a.left_neighbor is not None and a.left_neighbor == b.left_neighbor),
        float(a.right_neighbor is not None and a.right_neighbor == b.right_neighbor),
        independent_jaccard(a.local_bigrams, b.local_bigrams),
        independent_jaccard(a.local_char_trigrams, b.local_char_trigrams),
        float(a.focus_casefold == b.focus_casefold),
        abs(len(a.window_tokens)-len(b.window_tokens))/max(1, len(a.window_tokens), len(b.window_tokens)),
        abs(a.relative_focus_position-b.relative_focus_position),
    )


def reference_digest(prepared, compiled):
    records = []
    for i, j in PAIRS:
        for x, y in ((i, j), (j, i)):
            original = compare_prepared_contexts(prepared[x], prepared[y])
            actual = compare_compiled_contexts(compiled[x], compiled[y])
            if actual != original or actual.vector != independent(prepared[x], prepared[y]):
                raise AssertionError(f"source/compiled/independent parity failure: {x}, {y}")
            records.append([x, y, *actual.vector])
    return len(records), sha256_bytes(canonical(records))


def paired(first, second):
    a, b = [], []
    for _ in range(3):
        if first() != second():
            raise AssertionError("timed arms did not compute equal checksum")
    was_gc = gc.isenabled()
    gc.disable()
    try:
        for index in range(REPEATS):
            order = ((first, a), (second, b))
            if index % 2:
                order = order[::-1]
            for fn, raw in order:
                begin = time.perf_counter_ns()
                result = fn()
                raw.append(time.perf_counter_ns() - begin)
                if result != expected_checksum:
                    raise AssertionError("timing arm changed result")
    finally:
        if was_gc:
            gc.enable()
    median_a, median_b = statistics.median(a), statistics.median(b)
    return {
        "baseline_ns": a, "candidate_ns": b,
        "baseline_median_ns": median_a,
        "candidate_median_ns": median_b,
        "baseline_over_candidate": median_a / median_b,
    }


def execute():
    cpus = pin_two_cpus()
    prepared = make_prepared()
    compiled = tuple(compile_context_sets(p) for p in prepared)
    count, equality_digest = reference_digest(prepared, compiled)
    assert count == 512
    assert len(prepared) == 64 and len(PAIRS) == 256

    def baseline_one():
        return sum(compare_prepared_contexts(prepared[i], prepared[j]).whole_jaccard
                   for i, j in PAIRS)

    def compiled_one():
        return sum(compare_compiled_contexts(
            compile_context_sets(prepared[i]),
            compile_context_sets(prepared[j])).whole_jaccard
                   for i, j in PAIRS)

    def baseline_four():
        return sum(baseline_one() for _ in range(4))

    def warm_four():
        return sum(
            sum(compare_compiled_contexts(compiled[i], compiled[j]).whole_jaccard
                for i, j in PAIRS)
            for _ in range(4)
        )

    def build_included_four():
        built = tuple(compile_context_sets(p) for p in prepared)
        return sum(
            sum(compare_compiled_contexts(built[i], built[j]).whole_jaccard
                for i, j in PAIRS)
            for _ in range(4)
        )

    global expected_checksum
    expected_checksum = baseline_four()
    runs = {
        "warm_four": paired(baseline_four, warm_four),
        "build_included_four": paired(baseline_four, build_included_four),
    }
    expected_checksum = baseline_one()
    runs["one_off_pair"] = paired(baseline_one, compiled_one)
    receipt = {
        "study": "EXP032", "protocol": 1, "seed": SEED,
        "python": platform.python_version(),
        "hashseed": os.environ.get("PYTHONHASHSEED"),
        "affinity": list(cpus),
        "commit": os.environ.get("GITHUB_SHA", "unverified-local"),
        "source_sha256": {
            path: sha256_bytes((ROOT / path).read_bytes())
            for path in (
                "src/tokenizer_engine/context_features.py",
                "src/tokenizer_engine/context_sets.py",
                "experiments/context_set_reuse/benchmark.py",
            )
        },
        "fixture_sha256": sha256_bytes(canonical({"texts": TEXTS, "pairs": PAIRS})),
        "reference_checks": count,
        "reference_sha256": equality_digest,
        "context_count": 64, "pair_count": 256, "consumers": 4,
        "runs": runs,
    }
    receipt["raw_timing_sha256"] = sha256_bytes(canonical({
        name: {"baseline_ns": val["baseline_ns"], "candidate_ns": val["candidate_ns"]}
        for name, val in runs.items()
    }))
    return receipt


if __name__ == "__main__":
    print("EXP032_RECEIPT_JSON=" + canonical(execute()).decode("utf-8"), flush=True)
