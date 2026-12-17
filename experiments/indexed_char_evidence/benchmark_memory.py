"""Compare native scoring paths without changing previous benchmarks."""
import json
import os
import random
import statistics
import time
import tracemalloc
from tokenizer_engine.char_evidence import compile_char_evidence
from tokenizer_engine.indexed_char_evidence import compile_indexed_char_evidence
from grouped_postings import compile_grouped_postings
from tokenizer_engine.indexed_char_evidence import PreparedCharComparison
from math import fsum, sqrt


def hoisted(indexed, query):
    profile = indexed._profile
    profile._checked_query(query)
    contributions = {}
    for gram in sorted(query.grams):
        ids = indexed._postings.get(gram, ())
        if ids:
            weight = profile._weights_sq[gram]
            for index in ids:
                contributions.setdefault(index, []).append(weight)
    scores = [0.0] * profile.documents
    if query.squared_norm > 0:
        for index, weights in contributions.items():
            norm = profile._norms_sq[index]
            if norm:
                scores[index] = fsum(weights) / sqrt(query.squared_norm * norm)
    return PreparedCharComparison(tuple(scores), tuple(sorted(contributions)))


def run():
    cores = sorted(os.sched_getaffinity(0))[:2]
    if len(cores) != 2:
        raise RuntimeError("two cores required")
    os.sched_setaffinity(0, cores)
    rows = []
    for seed in (291, 292):
        for alphabet in ("ab", "abcdefghijklmnopqrstuvwxyzåäö"):
            for unique in (25, 250, 500, 750, 1000):
                rng = random.Random(seed)
                pool = ["".join(rng.choices(alphabet, k=16)) for _ in range(unique)]
                profile = compile_char_evidence(pool[i % unique] for i in range(1000))
                builds = {}
                for label, factory in (("indexed", compile_indexed_char_evidence),
                                       ("grouped", compile_grouped_postings)):
                    start = time.perf_counter_ns()
                    obj = factory(profile)
                    builds[label] = time.perf_counter_ns() - start
                    if label == "indexed":
                        indexed = obj
                    else:
                        grouped = obj
                build_samples = {"indexed": [], "grouped": []}
                build_peak = {}
                for i in range(6):
                    factories = [("indexed", compile_indexed_char_evidence), ("grouped", compile_grouped_postings)]
                    if i % 2:
                        factories.reverse()
                    for label, factory in factories:
                        start = time.perf_counter_ns()
                        temp = factory(profile)
                        build_samples[label].append(time.perf_counter_ns() - start)
                        del temp
                for label, factory in factories:
                    tracemalloc.start()
                    temp = factory(profile)
                    build_peak[label] = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    del temp
                queries = [profile.prepare("".join(rng.choices(alphabet, k=16)))
                           for _ in range(32)]
                for query in queries:
                    expected = profile.cosines(query)
                    a = indexed.prepare_comparison(query)
                    b = grouped.compare(query)
                    c = hoisted(indexed, query)
                    if c != a or a.scores != expected or b.scores != expected or a.matching_documents != b.matching_documents:
                        raise AssertionError("comparison mismatch")
                query_peak = {}
                for label, fn in (("indexed", lambda: [indexed.prepare_comparison(q) for q in queries]), ("hoisted", lambda: [hoisted(indexed, q) for q in queries]), ("grouped", lambda: [grouped.compare(q) for q in queries])):
                    tracemalloc.start()
                    output = fn()
                    query_peak[label] = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    del output
                pairs = []
                for i in range(8):
                    methods = [("ordinary", lambda: [profile.cosines(q) for q in queries]),
                               ("indexed", lambda: [indexed.prepare_comparison(q) for q in queries]),
                               ("hoisted", lambda: [hoisted(indexed, q) for q in queries]),
                               ("grouped", lambda: [grouped.compare(q) for q in queries])]
                    methods = methods[i % 4:] + methods[:i % 4]
                    row = {}
                    for label, fn in methods:
                        start = time.perf_counter_ns()
                        fn()
                        row[label] = time.perf_counter_ns() - start
                    pairs.append(row)
                rows.append(dict(seed=seed, alphabet=alphabet, requested_unique=unique,
                                 actual_groups=len(grouped.groups), builds_ns=builds,
                                 build_samples_ns=build_samples, build_peak_bytes=build_peak,
                                 query_peak_bytes=query_peak,
                                 timings_ns=pairs, exact_scores=32000,
                                 medians_ns={k: statistics.median(p[k] for p in pairs)
                                             for k in pairs[0]}))
    return dict(cores=cores, rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
