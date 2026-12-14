"""Frozen EXP039 two-core exact-rank full-compiler comparison.

Reuses the original EXP034 authored fixture source, never its original
benchmark outcome. Fails if unavailable CPU budget or public parity breaks.
Run only after this source and controls are committed, not during authoring.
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
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine import stable_compound_rank as module


SEED = 39039
ROUNDS = 9
EXPECTED_ARMS = ("sparse_mixed", "dense_repeated", "distinct_negative")


def source_digest():
    path = Path(__file__).resolve()
    fixture_path = Path(__import__(
        "experiments.stable_score_reuse.benchmark",
        fromlist=["cohorts"],
    ).__file__).resolve()
    return {
        "benchmark_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "fixture_source_sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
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
    # Stable in the pinned CPython version. Digests are *additional* to full
    # dataclass equality, never a stand-in for source reconstruction.
    return hashlib.sha256(repr(rows).encode("utf-8")).hexdigest()


def rank_key_call_count(model, word, strategy):
    """Untimed component diagnostic on only one representative source word."""
    with patch.object(module, "_rank_key", wraps=module._rank_key) as key_fn:
        compiled = module.compile_stable_compound_rank(
            model, word, max_k=16, beam_strategy=strategy,
        )
        return key_fn.call_count, compiled


def pair_digest(name, i, order, reference_ns, ordered_ns):
    canonical = (
        f"EXP039|{name}|{i}|{','.join(order)}|"
        f"{reference_ns}|{ordered_ns}\n"
    )
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def run(commit):
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("EXP039 requires PYTHONHASHSEED=0")
    available = sorted(os.sched_getaffinity(0))
    if len(available) < 2:
        raise RuntimeError("EXP039 requires exactly 2 available CPU cores")
    cpus = [0, 1] if all(c in available for c in (0, 1)) else available[:2]
    os.sched_setaffinity(0, cpus)
    if sorted(os.sched_getaffinity(0)) != cpus:
        raise RuntimeError("Failed to pin exactly 2 CPU cores")
    receipt = {
        "experiment": "EXP039", "source_commit": commit,
        "rounds": ROUNDS, "seed": SEED, "hashseed": "0",
        "cpu_affinity": cpus, "python": platform.python_version(),
        "platform": platform.platform(),
        "source": source_digest(), "arms": [],
    }
    groups = cohorts()
    if tuple(item[0] for item in groups) != EXPECTED_ARMS:
        raise AssertionError("EXP034 source cohorts changed")
    for name, model, words, lexicon in groups:
        if len(words) != 64:
            raise AssertionError("EXP039 fixed 64-word cohort violated")
        _, warm_reference = compile_batch(model, words, "reference")
        _, warm_ordered = compile_batch(model, words, "ordered")
        if warm_reference != warm_ordered:
            raise AssertionError(name + " failed warm full public equality")
        # Independent EX034 arithmetic reuse must stay compatible as well.
        for word in words:
            base = module.compile_stable_compound_rank(
                model, word, reuse_atomic_scores=True,
            )
            opt = module.compile_stable_compound_rank(
                model, word, reuse_atomic_scores=True, beam_strategy="ordered",
            )
            if base != opt:
                raise AssertionError(name + " changed EXP034 opt-in arithmetic")
        reference_key_calls, representative_reference = rank_key_call_count(
            model, words[0], "reference",
        )
        ordered_key_calls, representative_ordered = rank_key_call_count(
            model, words[0], "ordered",
        )
        if representative_reference != representative_ordered:
            raise AssertionError(name + " changed source under key inspection")
        pairs = []
        for i in range(ROUNDS):
            order = ("reference", "ordered") if i % 2 == 0 else (
                "ordered", "reference",
            )
            elapsed = {}
            rows = {}
            for strategy in order:
                gc.collect()  # outside timer, symmetric preparation
                elapsed[strategy], rows[strategy] = compile_batch(
                    model, words, strategy,
                )
            if rows["reference"] != rows["ordered"]:
                raise AssertionError(name + " failed exact public result parity")
            if rows["reference"] != warm_reference:
                raise AssertionError(name + " changed result during timed rounds")
            ref_ns = elapsed["reference"]
            ord_ns = elapsed["ordered"]
            pairs.append({
                "iteration": i, "order": list(order),
                "reference_ns": ref_ns, "ordered_ns": ord_ns,
                "pair_sha256": pair_digest(name, i, order, ref_ns, ord_ns),
            })
        median_reference = statistics.median(
            pair["reference_ns"] for pair in pairs
        )
        median_ordered = statistics.median(
            pair["ordered_ns"] for pair in pairs
        )
        receipt["arms"].append({
            "name": name, "words": len(words), "lexicon_size": len(lexicon),
            "fixture_sha256": freeze_hash(lexicon, words),
            "public_identity_sha256": public_identity(warm_reference),
            "source_edges": sum(x.source_edge_count for x in warm_reference),
            "examined_updates": sum(x.examined_updates for x in warm_reference),
            "atomic_evaluations": sum(
                x.atomic_score_evaluations for x in warm_reference),
            "representative_key_calls": {
                "reference": reference_key_calls,
                "ordered": ordered_key_calls,
            },
            "raw_pairs": pairs, "median_reference_ns": median_reference,
            "median_ordered_ns": median_ordered,
            "relative_speedup": median_reference / median_ordered,
            "all_full_public_results_equal": True,
        })
    return receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Refusing to overwrite original receipt: " + str(args.output))
    result = run(args.source_commit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(result, indent=2, sort_keys=True) + "\n"
    args.output.write_text(data, encoding="utf-8")
    print("EXP039_ORIGINAL_SHA256", hashlib.sha256(data.encode("utf-8")).hexdigest())
    print("EXP039_ORIGINAL_JSON_START")
    print(data, end="")
    print("EXP039_ORIGINAL_JSON_END")
    for arm in result["arms"]:
        print(arm["name"], "speedup", round(arm["relative_speedup"], 3),
              "key calls", arm["representative_key_calls"])


if __name__ == "__main__":
    main()
