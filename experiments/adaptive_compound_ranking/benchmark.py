"""EXP028 three-arm exact Python lexical component benchmark.

Run from repository root with PYTHONHASHSEED=0 in an exact GitHub checkout.
Frozen EXP026/EXP027 authored fixtures and original source paths reused.
Never call the original analyzer a second time to select the adaptive branch.
"""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer
from tokenizer_engine.adaptive_compounds import AdaptiveCompoundTokenizer

BASELINE = "5df0f587ec788fb1938d765484b76a477e30e608"
FROZEN_FIXTURE = "7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8"
SOURCES = {
    "original": "src/tokenizer_engine/compounds.py",
    "bounded": "src/tokenizer_engine/bounded_compounds.py",
    "adaptive": "src/tokenizer_engine/adaptive_compounds.py",
}


def frozen_fixture():
    path = (Path(__file__).resolve().parents[1]
            / "lexeme_weight_reuse" / "benchmark.py")
    spec = importlib.util.spec_from_file_location("exp028_original_fixture", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load original EXP026 frozen synthetic fixture")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    scenarios = module.scenarios()
    canonical = json.dumps([
        [name, lexicon, words, operation, top_k, max_parts]
        for name, lexicon, words, operation, top_k, max_parts in scenarios
    ], sort_keys=True, ensure_ascii=False).encode("utf-8")
    sha = hashlib.sha256(canonical).hexdigest()
    if sha != FROZEN_FIXTURE:
        raise RuntimeError("Frozen historical fixture changed")
    return module, scenarios


def source_identities():
    original = {}
    for key in ("original", "bounded"):
        path = SOURCES[key]
        old_bytes = subprocess.check_output(
            ["git", "show", f"{BASELINE}:{path}"]
        )
        current_bytes = Path(path).read_bytes()
        if old_bytes != current_bytes:
            raise RuntimeError(f"Existing {key} implementation was changed")
        original[key] = hashlib.sha256(old_bytes).hexdigest()
    original["adaptive"] = hashlib.sha256(
        Path(SOURCES["adaptive"]).read_bytes()
    ).hexdigest()
    return original


def guard(rows):
    by_name = {r["name"]: r for r in rows}
    def ratio(row, baseline, candidate):
        return row[f"{baseline}_median_ns"] / row[f"{candidate}_median_ns"]
    return {
        "dense_speedup_vs_original": ratio(by_name["dense_decide"], "original", "adaptive"),
        "dense_fraction_of_bounded_speed": ratio(by_name["dense_decide"], "bounded", "adaptive"),
        "sparse_vs_original": ratio(by_name["sparse_decide"], "original", "adaptive"),
        "unicode_vs_original": ratio(by_name["unicode_analyze"], "original", "adaptive"),
        "unknown_vs_original": ratio(by_name["unknown_decide"], "original", "adaptive"),
        "cold_vs_original": ratio(by_name["cold_construct"], "original", "adaptive"),
    }


def meets_guard(comparisons):
    return (
        comparisons["dense_speedup_vs_original"] >= 1.05
        and comparisons["dense_fraction_of_bounded_speed"] >= 0.90
        and all(comparisons[k] >= 0.97 for k in (
            "sparse_vs_original", "unicode_vs_original",
            "unknown_vs_original", "cold_vs_original"
        ))
    )


def run():
    helpers, grid = frozen_fixture()
    cores = helpers.configure_affinity()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("EXP028 requires PYTHONHASHSEED=0")
    src_hashes = source_identities()
    receipt = {
        "study": "EXP028",
        "protocol": "experiments/adaptive_compound_ranking/PROTOCOL_028.md",
        "baseline_commit": BASELINE,
        "candidate_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "source_sha256": src_hashes,
        "fixture_sha256": FROZEN_FIXTURE,
        "hash_seed": "0", "python": sys.version.split()[0],
        "affinity_cores": cores, "rounds": 9,
        "admission": {"min_k": 4, "min_parts": 3,
                      "min_edges": 24, "relative_edges_per_codepoint": 2},
        "scenarios": [],
    }
    classes = {
        "original": CompoundTokenizer,
        "bounded": BoundedCompoundTokenizer,
        "adaptive": AdaptiveCompoundTokenizer,
    }
    for name, lexicon, words, operation, top_k, max_parts in grid:
        # Validate all original public results at all four frozen depths.
        baseline_vs_bounded = helpers.compare_exact(
            CompoundTokenizer, BoundedCompoundTokenizer,
            lexicon, words, max_parts,
        )
        baseline_vs_adaptive = helpers.compare_exact(
            CompoundTokenizer, AdaptiveCompoundTokenizer,
            lexicon, words, max_parts,
        )
        if baseline_vs_adaptive != baseline_vs_bounded:
            raise AssertionError("Mismatched frozen public parity coverage")
        repeats = 4 if name in ("dense_decide", "cold_construct") else 10
        for key in ("original", "bounded", "adaptive"):
            helpers.time_one(
                classes[key], lexicon, words, operation,
                top_k, max_parts, 1
            )
        triplets = []
        order = ["original", "bounded", "adaptive"]
        for i in range(9):
            rotated = order[i % 3:] + order[:i % 3]
            sample = {}
            for key in rotated:
                sample[key] = helpers.time_one(
                    classes[key], lexicon, words, operation,
                    top_k, max_parts, repeats,
                )
            triplets.append({key + "_ns": sample[key] for key in order})
        medians = {
            key: statistics.median(x[key + "_ns"] for x in triplets)
            for key in order
        }
        receipt["scenarios"].append({
            "name": name, "operation": operation, "top_k": top_k,
            "words": len(words), "unique_words": len(set(words)),
            "lexemes": len(lexicon), "max_parts": max_parts,
            "repetitions": repeats,
            "full_baseline_bounded_parity": baseline_vs_bounded,
            "full_baseline_adaptive_parity": baseline_vs_adaptive,
            "timing_triplets_ns": triplets,
            **{key+"_median_ns": medians[key] for key in order},
            "speedup_vs_original": medians["original"] / medians["adaptive"],
            "adaptive_vs_bounded": medians["bounded"] / medians["adaptive"],
        })
    receipt["guard_metrics"] = guard(receipt["scenarios"])
    receipt["met_preregistered_mixed_guard"] = meets_guard(receipt["guard_metrics"])
    print("EXP028_RECEIPT_BEGIN")
    print(json.dumps(receipt, sort_keys=True, ensure_ascii=False, indent=2))
    print("EXP028_RECEIPT_END")
    return receipt


if __name__ == "__main__":
    run()
