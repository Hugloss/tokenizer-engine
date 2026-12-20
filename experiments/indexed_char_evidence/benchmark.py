"""Run from repository root with PYTHONPATH=src; Linux two-core affinity."""
import hashlib
import json
import os
import random
import statistics
import time
import tracemalloc

from tokenizer_engine.char_evidence import compile_char_evidence
from tokenizer_engine.indexed_char_evidence import compile_indexed_char_evidence


def run():
    cores = sorted(os.sched_getaffinity(0))[:2]
    if len(cores) != 2:
        raise RuntimeError("two CPU cores required")
    os.sched_setaffinity(0, cores)
    results = []
    for name, alphabet in (("sparse", "abcdefghijklmnopqrstuvwxyzåäö"),
                           ("dense", "ab")):
        rng = random.Random(183)
        def word():
            return "".join(rng.choices(alphabet, k=16))
        docs = [word() for _ in range(1000)]
        texts = [word() for _ in range(64)]
        profile = compile_char_evidence(docs)
        tracemalloc.start()
        index = compile_indexed_char_evidence(profile)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        start = time.perf_counter_ns()
        index = compile_indexed_char_evidence(profile)
        build_ns = time.perf_counter_ns() - start
        queries = [profile.prepare(text) for text in texts]
        baseline = [profile.cosines(q) for q in queries]
        candidate = [index.prepare_comparison(q) for q in queries]
        if baseline != [c.scores for c in candidate]:
            raise AssertionError("score mismatch")
        pairs = []
        for i in range(9):
            timings = {}
            methods = [("baseline", lambda: [profile.cosines(q) for q in queries]),
                       ("indexed", lambda: [index.prepare_comparison(q) for q in queries])]
            if i % 2:
                methods.reverse()
            for label, fn in methods:
                start = time.perf_counter_ns()
                fn()
                timings[label] = time.perf_counter_ns() - start
            pairs.append(timings)
        results.append({"workload": name, "documents": len(docs),
                        "queries": len(queries), "exact_scores": len(docs)*len(queries),
                        "fixture_sha256": hashlib.sha256(json.dumps([docs,texts]).encode()).hexdigest(),
                        "index_build_ns": build_ns, "index_build_peak_bytes": peak,
                        "pairs_ns": pairs,
                        "median_speedup": statistics.median(p["baseline"] for p in pairs) /
                                           statistics.median(p["indexed"] for p in pairs)})
    return {"cores": cores, "results": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
