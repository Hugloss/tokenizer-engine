"""Preregistered EXP046 original 2-core paired incremental-key benchmark.

Frozen three 64-word EXP034 cohorts; compare EXP039 ordered baseline to new
ordered_prefix_keys, not the older reference sorting implementation.
Source identities, output digests and ALL original raw timings are archived.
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
from unittest.mock import patch

from experiments.stable_score_reuse.benchmark import cohorts, freeze_hash
from experiments.stable_score_reuse import benchmark as fixture_module
from tokenizer_engine import stable_compound_rank as module


SEED = 46046
ROUNDS = 9
ORIGINAL_ARMS = ("sparse_mixed", "dense_repeated", "distinct_negative")
MODES = ("ordered", "ordered_prefix_keys")
REQUIRED_FIXTURES = {
    "sparse_mixed": "cbd49273c0d40d62acd4be4c89f6a9083ea568ee09188cb1090d6436a63e920b",
    "dense_repeated": "4d42d6820f58fa32ecbb120001224585b464fbb7785054919918f8beba3ba198",
    "distinct_negative": "146460db333d75f6dba804dea48e8b59bcce2643462e47ec703d4a46b2746602",
}


def source_inventory():
    return {
        "benchmark_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "fixture_source_sha256": hashlib.sha256(
            Path(fixture_module.__file__).read_bytes()).hexdigest(),
    }


def compile_batch(model, words, strategy):
    start = time.perf_counter_ns()
    rows = tuple(
        module.compile_stable_compound_rank(
            model, word, max_k=16, beam_strategy=strategy,
            reuse_atomic_scores=False,
        ) for word in words
    )
    return time.perf_counter_ns() - start, rows


def public_identity(rows):
    return hashlib.sha256(repr(rows).encode("utf-8")).hexdigest()


def key_function_calls(model, word, strategy):
    """Untimed diagnostic only; not equivalent to total key comparisons."""
    with patch.object(module, "_rank_key", wraps=module._rank_key) as spy:
        row = module.compile_stable_compound_rank(
            model, word, max_k=16, beam_strategy=strategy,
        )
        return spy.call_count, row


def paired_hash(name, index, order, ordered_ns, prefix_ns):
    text = (f"EXP046|{name}|{index}|{','.join(order)}|"
            f"{ordered_ns}|{prefix_ns}\n")
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def run(original_checkout):
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("EXP046 requires PYTHONHASHSEED=0")
    available = sorted(os.sched_getaffinity(0))
    if len(available) < 2:
        raise RuntimeError("EXP046 requires two available CPU cores")
    cpus = [0, 1] if all(c in available for c in (0, 1)) else available[:2]
    os.sched_setaffinity(0, cpus)
    if sorted(os.sched_getaffinity(0)) != cpus:
        raise RuntimeError("could not pin two cores")
    record = {
        "experiment": "EXP046", "source_commit": original_checkout,
        "rounds": ROUNDS, "seed": SEED, "hashseed": "0",
        "cpu_affinity": cpus, "python": platform.python_version(),
        "platform": platform.platform(), "source": source_inventory(),
        "arms": [],
    }
    groups = cohorts()
    if tuple(x[0] for x in groups) != ORIGINAL_ARMS:
        raise AssertionError("original cohort names changed")
    for name, model, words, lexicon in groups:
        if len(words) != 64 or freeze_hash(lexicon, words) != REQUIRED_FIXTURES[name]:
            raise AssertionError("original frozen cohort identity changed")
        _, old = compile_batch(model, words, "ordered")
        _, new = compile_batch(model, words, "ordered_prefix_keys")
        if old != new:
            raise AssertionError(name + " failed warm public equivalence")
        for word in words:
            reuse_original = module.compile_stable_compound_rank(
                model, word, max_k=16, beam_strategy="ordered",
                reuse_atomic_scores=True,
            )
            reuse_opt = module.compile_stable_compound_rank(
                model, word, max_k=16, beam_strategy="ordered_prefix_keys",
                reuse_atomic_scores=True,
            )
            if reuse_original != reuse_opt:
                raise AssertionError(name + " changed EXP034 atomic reuse")
        original_keys, original_item = key_function_calls(
            model, words[0], "ordered")
        prefix_keys, prefix_item = key_function_calls(
            model, words[0], "ordered_prefix_keys")
        if original_item != prefix_item:
            raise AssertionError(name + " changed source under instrumentation")
        raw_pairs = []
        for iteration in range(ROUNDS):
            order = MODES if iteration % 2 == 0 else MODES[::-1]
            durations, rows = {}, {}
            for strategy in order:
                gc.collect()  # symmetric and OUTSIDE the measured code.
                durations[strategy], rows[strategy] = compile_batch(
                    model, words, strategy)
            if rows["ordered"] != rows["ordered_prefix_keys"]:
                raise AssertionError(name + " changed timed public output")
            if rows["ordered"] != old:
                raise AssertionError(name + " changed source under timed execution")
            a, b = durations[MODES[0]], durations[MODES[1]]
            raw_pairs.append({
                "iteration": iteration, "order": list(order),
                "ordered_ns": a, "prefix_ns": b,
                "pair_sha256": paired_hash(name, iteration, order, a, b),
            })
        median_old = statistics.median(x["ordered_ns"] for x in raw_pairs)
        median_new = statistics.median(x["prefix_ns"] for x in raw_pairs)
        record["arms"].append({
            "name": name, "words": 64, "lexicon_size": len(lexicon),
            "fixture_sha256": REQUIRED_FIXTURES[name],
            "public_identity_sha256": public_identity(old),
            "source_edges": sum(x.source_edge_count for x in old),
            "examined_updates": sum(x.examined_updates for x in old),
            "atomic_evaluations": sum(x.atomic_score_evaluations for x in old),
            "representative_rank_function_calls": {
                "ordered": original_keys, "ordered_prefix_keys": prefix_keys,
            },
            "raw_pairs": raw_pairs,
            "median_ordered_ns": median_old,
            "median_prefix_ns": median_new,
            "incremental_speedup": median_old / median_new,
            "full_public_identity_equal": True,
        })
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("original EXP046 receipts are never overwritten")
    result = run(args.source_commit)
    output = json.dumps(result, indent=2, sort_keys=True) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8")
    print("EXP046_ORIGINAL_SHA256", hashlib.sha256(output.encode("utf-8")).hexdigest())
    print("EXP046_ORIGINAL_JSON_START")
    print(output, end="")
    print("EXP046_ORIGINAL_JSON_END")
    for arm in result["arms"]:
        print(arm["name"], "speedup", round(arm["incremental_speedup"],4),
              "direct _rank_key calls", arm["representative_rank_function_calls"])


if __name__ == "__main__":
    main()
