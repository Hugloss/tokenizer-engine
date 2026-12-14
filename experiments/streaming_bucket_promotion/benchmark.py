"""EXP030 pinned three-arm 2-CPU lexical component benchmark.

Frozen historical EXP026 fixture retained, with a second separately authored
medium/one-shot grid preregistered in AMENDMENT_030_01. No publisher data.
"""

import hashlib
import importlib.util
import json
import os
import random
from pathlib import Path
import statistics
import subprocess
import sys

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer
from tokenizer_engine.streaming_compounds import StreamingCompoundTokenizer

BASELINE = "14397ab81ba98e593110d8667cfd52827dfc8ebe"
HISTORIC_SHA = "7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8"
SOURCES = {
    "original": "src/tokenizer_engine/compounds.py",
    "bounded": "src/tokenizer_engine/bounded_compounds.py",
    "streaming": "src/tokenizer_engine/streaming_compounds.py",
}
ARMS = {
    "original": CompoundTokenizer,
    "bounded": BoundedCompoundTokenizer,
    "streaming": StreamingCompoundTokenizer,
}


def frozen_fixture():
    path = (Path(__file__).resolve().parents[1]
            / "lexeme_weight_reuse" / "benchmark.py")
    spec = importlib.util.spec_from_file_location("exp030_frozen_fixture", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Missing original EXP026 authored workload")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.scenarios()
    canonical = json.dumps([
        [name, lexicon, words, operation, top_k, max_parts]
        for name, lexicon, words, operation, top_k, max_parts in base
    ], sort_keys=True, ensure_ascii=False).encode("utf-8")
    sha = hashlib.sha256(canonical).hexdigest()
    if sha != HISTORIC_SHA:
        raise RuntimeError("Historical EXP026/027 fixture was changed")
    return module, base


def scenarios():
    helpers, base = frozen_fixture()
    medium_lexicon = {
        "aa": 9, "aaa": 11, "aaaa": 14, "aaaaa": 7,
        "ab": 12, "aba": 8, "abaa": 9, "ba": 10,
        "baa": 5, "bab": 9, "baba": 7, "bb": 6,
        "bba": 7, "aab": 5, "abb": 6,
    }
    medium_words = (
        "aaabaaabaa", "aabaabaaabaaa", "abaabaababa", "baaabaaabaa",
        "aaaaabaaaa", "ababaababa", "ababababa", "aabaabaabaab",
        "abaabaabaaaa", "baaabaabaaba",
    ) * 5
    sparse_lexicon, sparse_words = base[0][1:3]
    shallow_words = sparse_words[:60] * 5
    extra = (
        ("medium_overlap_decide", medium_lexicon, medium_words, "decide", 3, 5),
        ("shallow_sparse_analyze", sparse_lexicon, shallow_words, "analyze", 1, 4),
    )
    # Independent new post-failure stress cohort; fixed before this run
    # in AMENDMENT_030_02, never used to choose the first promotion threshold.
    rng = random.Random(30031)
    holdout_vocab = {}
    for size in (2, 3, 4, 5):
        for _ in range(14):
            surface = "".join(rng.choices("abå", k=size))
            holdout_vocab[surface] = 1 + len(holdout_vocab) % 31
    for surface in ("aa", "aaa", "aaaa", "aab", "aba", "baa",
                    "bb", "bba", "åa", "aå", "åå", "åab", "abå"):
        holdout_vocab[surface] = 1 + len(holdout_vocab) % 31
    holdout_words = tuple(
        "".join(rng.choices("abå", k=rng.choice((8, 10, 12, 14))))
        for _ in range(72)
    ) * 2
    holdout = (("holdout_overlap_decide", holdout_vocab,
                holdout_words, "decide", 3, 5),)
    return helpers, base + extra + holdout


def fixture_hashes(grid):
    historic = grid[:5]
    extra = grid[5:7]
    holdout = grid[7:]
    def _sha(rows):
        raw = json.dumps([
            [name, lexicon, words, operation, top_k, max_parts]
            for name, lexicon, words, operation, top_k, max_parts in rows
        ], ensure_ascii=False, sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()
    if _sha(historic) != HISTORIC_SHA:
        raise RuntimeError("Original authored fixture changed")
    return {"historic": HISTORIC_SHA,
            "additional": _sha(extra), "independent_holdout": _sha(holdout)}


def source_identities():
    hashes = {}
    for key, path in SOURCES.items():
        data = Path(path).read_bytes()
        if key != "streaming":
            expected = subprocess.check_output(
                ["git", "show", f"{BASELINE}:{path}"]
            )
            if expected != data:
                raise RuntimeError(f"Original {key} implementation changed")
        hashes[key] = hashlib.sha256(data).hexdigest()
    return hashes


def metrics(rows):
    by_name = {r["name"]: r for r in rows}
    def ratio(name, before, after):
        row = by_name[name]
        return row[f"{before}_median_ns"] / row[f"{after}_median_ns"]
    return {
        "dense_speedup_vs_original": ratio("dense_decide", "original", "streaming"),
        "dense_fraction_of_bounded_speed": ratio("dense_decide", "bounded", "streaming"),
        "sparse_vs_original": ratio("sparse_decide", "original", "streaming"),
        "unicode_vs_original": ratio("unicode_analyze", "original", "streaming"),
        "unknown_vs_original": ratio("unknown_decide", "original", "streaming"),
        "shallow_vs_original": ratio("shallow_sparse_analyze", "original", "streaming"),
        "cold_vs_original": ratio("cold_construct", "original", "streaming"),
        "medium_vs_original": ratio("medium_overlap_decide", "original", "streaming"),
        "holdout_vs_original": ratio("holdout_overlap_decide", "original", "streaming"),
    }


def guard(values):
    return (
        values["dense_speedup_vs_original"] >= 1.05
        and values["dense_fraction_of_bounded_speed"] >= 0.90
        and all(values[k] >= 0.97 for k in (
            "sparse_vs_original", "unicode_vs_original", "unknown_vs_original",
            "shallow_vs_original", "cold_vs_original",
            "holdout_vs_original"
        ))
    )


def run():
    helpers, grid = scenarios()
    cores = helpers.configure_affinity()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("EXP030 requires PYTHONHASHSEED=0")
    checksums = source_identities()
    receipt = {
        "study": "EXP030", "variant": "promotion4", "baseline_commit": BASELINE,
        "candidate_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "source_sha256": checksums,
        "fixture_sha256": fixture_hashes(grid),
        "hash_seed": "0", "python": sys.version.split()[0],
        "affinity_cores": cores, "rounds": 9,
        "promotion": {"min_bucket_size": 4, "min_top_k": 4},
        "scenarios": [],
    }
    for name, lexicon, words, operation, top_k, max_parts in grid:
        default_bounded = helpers.compare_exact(
            CompoundTokenizer, BoundedCompoundTokenizer,
            lexicon, words, max_parts,
        )
        default_streaming = helpers.compare_exact(
            CompoundTokenizer, StreamingCompoundTokenizer,
            lexicon, words, max_parts,
        )
        if default_streaming != default_bounded:
            raise AssertionError("Full parity coverage mismatched references")
        repeats = (4 if name in ("dense_decide", "cold_construct")
                   else 3 if name in ("medium_overlap_decide",
                                      "holdout_overlap_decide") else 10)
        for key in ("original", "bounded", "streaming"):
            helpers.time_one(ARMS[key], lexicon, words, operation,
                             top_k, max_parts, 1)
        order = ["original", "bounded", "streaming"]
        triples = []
        for i in range(9):
            rotated = order[i % 3:] + order[:i % 3]
            sample = {}
            for key in rotated:
                sample[key] = helpers.time_one(
                    ARMS[key], lexicon, words, operation,
                    top_k, max_parts, repeats
                )
            triples.append({key+"_ns": sample[key] for key in order})
        medians = {
            key: statistics.median(x[key+"_ns"] for x in triples)
            for key in order
        }
        receipt["scenarios"].append({
            "name": name, "operation": operation, "top_k": top_k,
            "words": len(words), "unique_words": len(set(words)),
            "lexemes": len(lexicon), "max_parts": max_parts,
            "repetitions": repeats,
            "full_baseline_bounded_parity": default_bounded,
            "full_baseline_streaming_parity": default_streaming,
            "timing_triplets_ns": triples,
            **{key+"_median_ns": medians[key] for key in order},
            "speedup_vs_original": medians["original"] / medians["streaming"],
            "streaming_vs_bounded": medians["bounded"] / medians["streaming"],
        })
    receipt["guard_metrics"] = metrics(receipt["scenarios"])
    receipt["met_preregistered_mixed_guard"] = guard(receipt["guard_metrics"])
    print("EXP030_RECEIPT_BEGIN")
    print(json.dumps(receipt, sort_keys=True, ensure_ascii=False, indent=2))
    print("EXP030_RECEIPT_END")
    return receipt


if __name__ == "__main__":
    run()
