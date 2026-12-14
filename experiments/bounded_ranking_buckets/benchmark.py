"""EXP027 frozen two-core, exact-baseline paired lexical DP benchmark.

The authored fixtures and helper functions are imported unmodified from the
merged EXP026 benchmark. Source is loaded verbatim from the pinned parent Git
commit, not reimplemented. All nine timing pairs and original failures print.
"""

import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import subprocess
import sys
import types

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer

BASELINE = "39767b5cb24be22bf0c4b0438ef42d885e1c68d0"
SOURCE = "src/tokenizer_engine/compounds.py"
FIXTURE_SHA256 = "7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8"


def _historical_fixture():
    path = Path(__file__).resolve().parents[1] / "lexeme_weight_reuse" / "benchmark.py"
    spec = importlib.util.spec_from_file_location("exp027_historical_fixture", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Frozen EXP026 authored workload unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_baseline():
    source = subprocess.check_output(
        ["git", "show", f"{BASELINE}:{SOURCE}"], text=True
    )
    module_name = "exp027_frozen_original_compounds"
    module = types.ModuleType(module_name)
    sys.modules[module_name] = module
    exec(compile(source, module_name, "exec"), module.__dict__)
    return module.CompoundTokenizer, source


def fixture_identity(grid):
    raw = json.dumps([
        [name, vocab, words, method, k, max_parts]
        for name, vocab, words, method, k, max_parts in grid
    ], sort_keys=True, ensure_ascii=False).encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    if sha != FIXTURE_SHA256:
        raise RuntimeError("historical authored synthetic fixture changed")
    return sha


def run():
    old_helpers = _historical_fixture()
    cores = old_helpers.configure_affinity()
    baseline, old_source = load_baseline()
    grid = old_helpers.scenarios()
    fixture_sha = fixture_identity(grid)
    candidate_source = Path("src/tokenizer_engine/bounded_compounds.py").read_text(
        encoding="utf-8"
    )
    default_source = Path(SOURCE).read_text(encoding="utf-8")
    if default_source != old_source:
        raise AssertionError("Original default compound analyzer was modified")
    receipt = {
        "study": "EXP027", "variant": "opt_in",
        "candidate_source_path": "src/tokenizer_engine/bounded_compounds.py",
        "original_default_unchanged": True,
        "baseline_commit": BASELINE,
        "candidate_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "baseline_sha256": hashlib.sha256(old_source.encode()).hexdigest(),
        "candidate_sha256": hashlib.sha256(candidate_source.encode()).hexdigest(),
        "fixture_sha256": fixture_sha,
        "python": sys.version.split()[0],
        "hash_seed": __import__("os").environ.get("PYTHONHASHSEED"),
        "affinity_cores": cores, "rounds": 9,
        "scenarios": [],
    }
    if receipt["hash_seed"] != "0":
        raise RuntimeError("EXP027 paired benchmark requires PYTHONHASHSEED=0")
    for name, vocab, words, operation, top_k, max_parts in grid:
        # Exact byte/score/decision/offset parity for every distinct word
        # and both public APIs, k in {1, 3, 8, 16}.
        parity = old_helpers.compare_exact(
            baseline, BoundedCompoundTokenizer, vocab, words, max_parts
        )
        repetitions = 4 if name in ("dense_decide", "cold_construct") else 10
        old_helpers.time_one(
            baseline, vocab, words, operation, top_k, max_parts, 1
        )
        old_helpers.time_one(
            BoundedCompoundTokenizer, vocab, words, operation, top_k, max_parts, 1
        )
        pairs = []
        for i in range(9):
            order = (("old", baseline), ("new", BoundedCompoundTokenizer))
            if i % 2:
                order = tuple(reversed(order))
            result = {}
            for key, cls in order:
                result[key] = old_helpers.time_one(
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
    print("EXP027_RECEIPT_BEGIN")
    print(json.dumps(receipt, sort_keys=True, ensure_ascii=False, indent=2))
    print("EXP027_RECEIPT_END")
    return receipt


if __name__ == "__main__":
    run()
