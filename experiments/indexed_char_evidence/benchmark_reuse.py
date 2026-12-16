"""Additional CHAREVID002 controls; original benchmark remains unchanged."""
import json
import os
import random
import statistics
import time

from tokenizer_engine.char_evidence import compile_char_evidence
from tokenizer_engine.indexed_char_evidence import compile_indexed_char_evidence


def timed(fn):
    start = time.perf_counter_ns()
    result = fn()
    return time.perf_counter_ns() - start, result


def run():
    cores = sorted(os.sched_getaffinity(0))[:2]
    if len(cores) != 2:
        raise RuntimeError("two CPU cores required")
    os.sched_setaffinity(0, cores)
    results = []
    for name, alphabet in (("sparse", "abcdefghijklmnopqrstuvwxyzåäö"),
                           ("dense", "ab"), ("identical", "a")):
        rng = random.Random(184)
        docs = ["".join(rng.choices(alphabet, k=16)) for _ in range(1000)]
        profile = compile_char_evidence(docs)
        builds = [timed(lambda: compile_indexed_char_evidence(profile))[0]
                  for _ in range(5)]
        index = compile_indexed_char_evidence(profile)
        query = profile.prepare(docs[0])
        expected = profile.cosines(query)
        snapshot = index.prepare_comparison(query)
        assert snapshot.scores == expected
        assert snapshot.matching_documents == tuple(
            i for i in range(profile.documents) if profile.shared_grams(query, i))
        for consumers in (1, 4, 16):
            def baseline():
                return tuple(profile.cosines(query) for _ in range(consumers))

            def indexed():
                return tuple(index.prepare_comparison(query).scores
                             for _ in range(consumers))

            def reuse():
                prepared = index.prepare_comparison(query)
                return tuple(prepared.scores for _ in range(consumers))

            pairs = []
            for i in range(9):
                methods = [("baseline", baseline), ("indexed", indexed), ("reuse", reuse)]
                methods = methods[i % 3:] + methods[:i % 3]
                row = {}
                for label, fn in methods:
                    elapsed, output = timed(fn)
                    assert output == (expected,) * consumers
                    row[label] = elapsed
                pairs.append(row)
            medians = {k: statistics.median(p[k] for p in pairs) for k in pairs[0]}
            saved = medians["baseline"] - medians["reuse"]
            results.append({"workload": name, "consumers": consumers,
                            "build_ns": builds, "pairs_ns": pairs, "medians_ns": medians,
                            "break_even_query_groups": (
                                statistics.median(builds) / saved if saved > 0 else None),
                            "matching_documents": len(snapshot.matching_documents)})
    return {"cores": cores, "results": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
