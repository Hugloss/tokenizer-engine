"""EXP016: controlled repeat-analysis vs reusable-snapshot timing.

No model fits or claims about generative-tokenizer quality. Source corpus is
an authored synthetic compound fixture, not independently annotated Swedish.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import time

from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "compound_lattice"))
from fixture import make_fixture   # noqa: E402
sys.path.pop(0)

TOP_K = (1, 3, 8)
ROUNDS = 9


def run() -> dict:
    lexicon, splits = make_fixture()
    words = sorted(row.word for rows in splits.values() for row in rows)
    if len(words) != 313 or len(set(words)) != 313:
        raise RuntimeError("unexpected frozen fixture size")
    tokenizer = CompoundTokenizer(lexicon)

    def repeated():
        return tuple(tuple(tokenizer.decide(w, top_k=k) for k in TOP_K)
                     for w in words)

    def reused():
        return tuple(tuple(snapshot.decision_top_k(k) for k in TOP_K)
                     for w in words for snapshot in (prepare_compound(tokenizer, w),))

    base = repeated()
    candidate = reused()
    if base != candidate:
        raise ValueError("snapshot changed existing compound decision semantics")
    baseline_ns, reused_ns = [], []
    for round_index in range(ROUNDS):
        sequence = (("baseline", repeated), ("snapshot", reused))
        if round_index % 2:
            sequence = tuple(reversed(sequence))
        for name, operation in sequence:
            start = time.perf_counter_ns()
            value = operation()
            elapsed = time.perf_counter_ns() - start
            if value != base:
                raise RuntimeError("output changed during timed measurements")
            (baseline_ns if name == "baseline" else reused_ns).append(elapsed)
    baseline_med = statistics.median(baseline_ns)
    reused_med = statistics.median(reused_ns)
    return {
        "words": len(words),
        "requests_per_word": list(TOP_K),
        "total_decisions_per_arm": len(words) * len(TOP_K),
        "lexical_full_dp_invocations_per_arm": {
            "baseline": len(words) * len(TOP_K),
            "snapshot": len(words),
        },
        "all_decisions_exactly_equivalent": True,
        "rounds": ROUNDS,
        "baseline_ns": baseline_ns,
        "snapshot_ns": reused_ns,
        "baseline_median_ns": baseline_med,
        "snapshot_median_ns": reused_med,
        "measured_ratio": baseline_med / reused_med,
        "vocab_size": len(lexicon),
        "synthetic_only": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("never overwrite completed receipts")
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 2:
        raise RuntimeError("exactly two CPU-affinity cores required")
    files = (PROJECT / "src/tokenizer_engine/compounds.py",
             PROJECT / "src/tokenizer_engine/compound_snapshot.py",
             HERE.parent / "compound_lattice/fixture.py",
             Path(__file__))
    before = {str(f.relative_to(PROJECT)): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in files}
    measured = run()
    after = {str(f.relative_to(PROJECT)): hashlib.sha256(f.read_bytes()).hexdigest()
             for f in files}
    if before != after:
        raise RuntimeError("source changed during measurement")
    receipt = {"experiment": "016", "source_sha256": before,
               "python": platform.python_version(),
               "cpu_affinity": affinity, **measured}
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(receipt, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")
    print(json.dumps({k: receipt[k] for k in (
        "words", "baseline_median_ns", "snapshot_median_ns", "measured_ratio")},
        indent=2))


if __name__ == "__main__":
    main()
