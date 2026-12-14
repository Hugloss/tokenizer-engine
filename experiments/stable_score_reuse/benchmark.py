"""Preregistered EXP034 paired, two-core, synthetic full-compiler timings.

Run only after benchmark+tests are frozen in a source commit. Never overwrite
the original EXP018 receipt. Timings are end-to-end including source traversal.
"""
import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


SEED = 34034
ROUNDS = 9


def cohorts():
    lexicon = {
        "skog": 25, "väg": 20, "arbete": 25, "plats": 20,
        "räk": 31, "smörgås": 28, "bil": 15, "resa": 16,
    }
    sparse_base = (
        "skogsväg", "arbetsplats", "räksmörgås", "bilresa",
        "skog", "väg", "okändhet", "xylometra",
    )
    sparse_words = tuple(sparse_base[(i * 3 + i // 8) % len(sparse_base)]
                         for i in range(64))
    dense_model = CompoundTokenizer(
        {"aa": 7, "aaa": 11, "aaaa": 11, "aaaaa": 13},
        max_parts=6, max_word_length=128,
    )
    dense_words = tuple("a" * (18 + ((i * 5) % 7)) for i in range(64))
    distinct_model = CompoundTokenizer(
        {f"x{i:03d}": i + 1.25 for i in range(160)},
        max_parts=8, max_word_length=128,
        allow_s=False, allow_drop_e_s=False,
    )
    distinct_words = tuple(
        "".join(f"x{j:03d}" for j in range(i, i + 8))
        for i in range(64)
    )
    return (
        ("sparse_mixed", CompoundTokenizer(lexicon), sparse_words, lexicon),
        ("dense_repeated", dense_model, dense_words,
         {"aa": 7, "aaa": 11, "aaaa": 11, "aaaaa": 13}),
        ("distinct_negative", distinct_model, distinct_words,
         {f"x{i:03d}": i + 1.25 for i in range(160)}),
    )


def freeze_hash(lexicon, words):
    raw = json.dumps({"lexicon": lexicon, "words": words},
                     ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def measure(model, words, reuse):
    start = time.perf_counter_ns()
    rows = tuple(
        compile_stable_compound_rank(
            model, word, reuse_atomic_scores=reuse,
        ) for word in words
    )
    duration = time.perf_counter_ns() - start
    return duration, rows


def signature(rows):
    # Off-timer: immutable public evidence excluding deliberate work counter.
    return tuple((row.word, row.source_edges, row.ranked,
                  row.source_edge_count, row.examined_updates,
                  row.max_k, row.byte_offsets) for row in rows)


def run(source_commit):
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("Run EXP034 with PYTHONHASHSEED=0")
    available = sorted(os.sched_getaffinity(0))
    if len(available) < 2:
        raise RuntimeError("Two CPU cores required for EXP034")
    selected = [0, 1] if 0 in available and 1 in available else available[:2]
    os.sched_setaffinity(0, selected)
    if sorted(os.sched_getaffinity(0)) != selected:
        raise RuntimeError("Cannot lock to exactly two CPU cores")
    receipt = {
        "experiment": "EXP034", "source_commit": source_commit,
        "seed": SEED, "rounds": ROUNDS, "hashseed": "0",
        "affinity": selected, "python": platform.python_version(),
        "platform": platform.platform(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "arms": [],
    }
    for name, model, words, lexicon in cohorts():
        # Warm each *same* complete synthetic cohort, both variants, outside time.
        _, warm_base = measure(model, words, False)
        _, warm_reuse = measure(model, words, True)
        if signature(warm_base) != signature(warm_reuse):
            raise AssertionError(f"{name}: warm-up full public evidence mismatch")
        pairs = []
        for iteration in range(ROUNDS):
            order = (False, True) if iteration % 2 == 0 else (True, False)
            timed = {}
            rows = {}
            for reuse in order:
                gc.collect()  # outside measurement; same preparation for both
                timed[reuse], rows[reuse] = measure(model, words, reuse)
            if signature(rows[False]) != signature(rows[True]):
                raise AssertionError(f"{name}: raw full output mismatch")
            if any(row.atomic_score_evaluations != row.source_edge_count
                   for row in rows[False]):
                raise AssertionError("baseline atomic work count inconsistent")
            if any(row.atomic_score_evaluations != len({
                    edge.frequency
                    for group in row.source_edges for edge in group
                    }) for row in rows[True]):
                raise AssertionError("reused atomic work count inconsistent")
            pairs.append({
                "iteration": iteration,
                "order": ["reuse" if v else "default" for v in order],
                "default_ns": timed[False],
                "reuse_ns": timed[True],
            })
        median_default = statistics.median(x["default_ns"] for x in pairs)
        median_reuse = statistics.median(x["reuse_ns"] for x in pairs)
        receipt["arms"].append({
            "name": name, "lexicon_size": len(lexicon),
            "words": len(words), "fixture_sha256": freeze_hash(lexicon, words),
            "raw_pairs": pairs,
            "median_default_ns": median_default,
            "median_reuse_ns": median_reuse,
            "relative_speedup": median_default / median_reuse,
            "source_edges": sum(row.source_edge_count for row in warm_base),
            "default_atomic_evaluations":
                sum(row.atomic_score_evaluations for row in warm_base),
            "reused_atomic_evaluations":
                sum(row.atomic_score_evaluations for row in warm_reuse),
            "full_result_parity": True,
        })
    return receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists: archive, never overwrite receipts")
    receipt = run(args.source_commit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n",
                           encoding="utf-8")
    for item in receipt["arms"]:
        print(item["name"], "speedup", round(item["relative_speedup"], 3),
              "atomic", item["default_atomic_evaluations"],
              "->", item["reused_atomic_evaluations"])


if __name__ == "__main__":
    main()
