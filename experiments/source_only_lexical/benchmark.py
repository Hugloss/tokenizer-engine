"""EXP022: paired, exact-check gated cold-first-use lexical-source benchmark.

All inputs synthetic and fixed by PROTOCOL_022.md. This module imports the
original EXP018 fixture generator instead of copying or redefining its words.
"""
import argparse
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import time

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.lexical_source import (
    compile_compound_lexical_source, rerank_lexical_source,
)
from tokenizer_engine.policy_lattice_rerank import (
    CompoundScorePolicy, rerank_compiled_lexical_lattice,
)
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = HERE.parent / "policy_lattice_reuse" / "stable_benchmark_source.py"
SPEC = importlib.util.spec_from_file_location("_exp022_frozen_original", FROZEN)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("frozen experiment fixture unavailable")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
ARMS, WORDS, fixture, frozen_digest = (
    MODULE.ARMS, MODULE.WORDS, MODULE.fixture, MODULE.frozen_digest,
)
SEED = 18018
ROUNDS = 9
POLICIES = (
    CompoundScorePolicy(8, 2.0, 0.8, 0.5, 1.5, 0.0),
    CompoundScorePolicy(8, 1.5, 1.2, 0.6, 1.1, 0.0),
    CompoundScorePolicy(8, 3.0, 0.4, 1.0, 1.5, -1.0),
)
SOURCE_PATHS = (
    "src/tokenizer_engine/lexical_source.py",
    "src/tokenizer_engine/stable_compound_rank.py",
    "src/tokenizer_engine/policy_lattice_rerank.py",
    "src/tokenizer_engine/compounds.py",
    "src/tokenizer_engine/utf8.py",
    "experiments/source_only_lexical/benchmark.py",
    "experiments/source_only_lexical/test_lexical_source_grid.py",
    "tests/test_lexical_source.py",
    "experiments/policy_lattice_reuse/stable_benchmark_source.py",
    "experiments/stable_compound_rank/benchmark.py",
)


def model_for(vocab, policy):
    return CompoundTokenizer(
        vocab, max_parts=policy.max_parts, max_word_length=128,
        split_penalty=policy.split_penalty, linker_penalty=policy.linker_penalty,
        edit_penalty=policy.edit_penalty, whole_bonus=policy.whole_bonus,
        unknown_score=policy.unknown_score,
    )


def measure(fn):
    enabled = gc.isenabled()
    if enabled:
        gc.disable()
    try:
        started = time.perf_counter_ns()
        outcome = fn()
        return time.perf_counter_ns() - started, outcome
    finally:
        if enabled:
            gc.enable()


def summarize(pairs):
    baseline = statistics.median(x["legacy_cold_ns"] for x in pairs)
    candidate = statistics.median(x["source_only_cold_ns"] for x in pairs)
    return {
        "legacy_cold_median_ns": baseline,
        "source_only_cold_median_ns": candidate,
        "source_only_cold_speedup": baseline / candidate,
        "source_only_cold_regression": candidate > baseline,
    }


def signature(ranking):
    return tuple(
        (item.score_units, item.analysis.status,
         tuple((p.start, p.end, p.byte_start, p.byte_end, p.lexeme, p.linker, p.edit)
               for p in item.analysis.pieces))
        for item in ranking.ranked
    )


def source_sha256():
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-commit", required=True)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args(argv)
    if len(args.source_commit) != 40 or any(c not in "0123456789abcdef"
                                             for c in args.source_commit):
        cli.error("frozen 40-character source commit required")
    if args.output.exists():
        cli.error("refuse to overwrite any original receipt")
    affinity = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
    if len(affinity) != 2 or os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("exactly two CPU affinity cores and hash seed 0 required")
    hashes = source_sha256()
    evidence = []
    for arm in ARMS:
        vocab, words = fixture(arm)
        models = tuple(model_for(vocab, p) for p in POLICIES)
        p0 = models[0]

        # Verify exact graph, output path ordering and score semantics first.
        previous = tuple(compile_stable_compound_rank(p0, w) for w in words)
        sources = tuple(compile_compound_lexical_source(p0, w) for w in words)
        if not all(s.source_edges == old.source_edges
                   and s.byte_offsets == old.byte_offsets
                   and s.source_edge_count == old.source_edge_count
                   for s, old in zip(sources, previous)):
            raise AssertionError("source-only graph diverges from original")
        baseline = tuple(
            tuple(rerank_compiled_lexical_lattice(old, policy) for old in previous)
            for policy in POLICIES
        )
        candidate = tuple(
            tuple(rerank_lexical_source(src, policy) for src in sources)
            for policy in POLICIES
        )
        if baseline != candidate:
            raise AssertionError("ranking disagreement before any timing")
        if not all(item.analysis.verify_round_trip()
                   for group in candidate for rank in group for item in rank.ranked):
            raise AssertionError("source-only ranking lost bytes")

        baseline_hash = frozen_digest(
            [[signature(rank) for rank in group] for group in baseline])
        candidate_hash = frozen_digest(
            [[signature(rank) for rank in group] for group in candidate])
        if baseline_hash != candidate_hash:
            raise AssertionError("rank signature identity mismatch")
        expected = sum(len(rank.ranked) for group in baseline for rank in group)

        def baseline_build():
            return tuple(compile_stable_compound_rank(p0, w) for w in words)

        def candidate_build():
            return tuple(compile_compound_lexical_source(p0, w) for w in words)

        def baseline_all():
            built = baseline_build()
            return sum(len(rerank_compiled_lexical_lattice(src, p).ranked)
                       for p in POLICIES for src in built)

        def source_only_all():
            built = candidate_build()
            return sum(len(rerank_lexical_source(src, p).ranked)
                       for p in POLICIES for src in built)

        # The two original source-build times are visible, not free.
        legacy_build_ns, legacy_source = measure(baseline_build)
        candidate_build_ns, source_only_graph = measure(candidate_build)
        if (len(legacy_source) != WORDS or len(source_only_graph) != WORDS
                or baseline_all() != expected or source_only_all() != expected):
            raise AssertionError("warm-up mismatch")
        pairs = []
        for i in range(ROUNDS):
            if i % 2 == 0:
                old_ns, old_checksum = measure(baseline_all)
                new_ns, new_checksum = measure(source_only_all)
                order = "legacy,source_only"
            else:
                new_ns, new_checksum = measure(source_only_all)
                old_ns, old_checksum = measure(baseline_all)
                order = "source_only,legacy"
            if old_checksum != expected or new_checksum != expected:
                raise AssertionError("timed ranked-count mismatch")
            pairs.append({
                "pair": i, "order": order,
                "legacy_cold_ns": old_ns,
                "source_only_cold_ns": new_ns,
                "legacy_paths_checksum": old_checksum,
                "source_only_paths_checksum": new_checksum,
            })
        result = {
            "arm": arm, "words": WORDS, "lexemes": len(vocab),
            "vocab_sha256": frozen_digest(sorted(vocab.items())),
            "words_sha256": frozen_digest(words),
            "source_edges": sum(src.source_edge_count for src in sources),
            "source_ranked_paths": expected,
            "ranked_sha256": candidate_hash,
            "legacy_build_once_ns": legacy_build_ns,
            "source_only_build_once_ns": candidate_build_ns,
            "paired_timings": pairs,
            "summary": summarize(pairs),
        }
        evidence.append(result)
        print(json.dumps({"arm": arm, "speedup": result["summary"]["source_only_cold_speedup"],
                          "source_build_speedup": legacy_build_ns / candidate_build_ns}),
              flush=True)
    if hashes != source_sha256():
        raise RuntimeError("frozen implementation changed while timing")
    record = {
        "experiment": "022",
        "scope": "fictional_cold_component_only",
        "model_fits": 0, "source_commit": args.source_commit,
        "source_sha256": hashes,
        "python": platform.python_version(),
        "hash_seed": os.environ["PYTHONHASHSEED"],
        "cpu_affinity": affinity, "seed": SEED, "rounds": ROUNDS,
        "words_per_arm": WORDS, "policies": [vars(p) for p in POLICIES],
        "arms": evidence,
    }
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(record, handle, sort_keys=True, ensure_ascii=False,
                  separators=(",", ":"), allow_nan=False)
        handle.write("\n")
    return record


if __name__ == "__main__":
    main()
