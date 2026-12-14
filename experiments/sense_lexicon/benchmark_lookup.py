"""Frozen WSD003-L indexed lookup reuse microbenchmark (fictional data only)."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import random
from statistics import median
import sys
import time

from tokenizer_engine.sense_lexicon import SenseLexicon, SenseRecord, SurfaceForm


N_SENSES = 1500
N_QUERIES = 10000
REPEATS = 5
SEED = 12033
PROVENANCE = "WSD003:synthetic-benchmark"


def fixture():
    rng = random.Random(SEED)
    senses = tuple(SenseRecord(f"toy.{i:04d}", f"w{i:04d}", "NOUN",
                               "fictional benchmark term", PROVENANCE)
                   for i in range(N_SENSES))
    forms = tuple(SurfaceForm(f"w{i:04d}", f"toy.{i:04d}")
                  for i in range(N_SENSES))
    queries = tuple((f"w{rng.randrange(N_SENSES):04d}" if i % 4 != 3
                     else f"z{rng.randrange(N_SENSES):04d}")
                    for i in range(N_QUERIES))
    return senses, forms, queries


def scan_lookup(surface, forms, by_id):
    """Simple reference: re-read all source form rows every query."""
    return tuple(by_id[f.sense_id] for f in forms if f.surface == surface)


def run():
    senses, forms, queries = fixture()
    start_build = time.perf_counter()
    lexicon = SenseLexicon(senses, forms, ())
    build_seconds = time.perf_counter() - start_build
    by_id = {s.sense_id: s for s in senses}
    # Exhaustive correctness oracle before comparing cost.
    total = 0
    for q in queries:
        old = scan_lookup(q, forms, by_id)
        new = lexicon.lookup(q)
        if old != new:
            raise AssertionError(f"source scan/index disagree: {q!r}")
        total += len(old)
    if total != 7500:
        raise AssertionError("query distribution changed")
    dataset_bytes = json.dumps({
        "records": [s.sense_id for s in senses], "queries": queries,
    }, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sha = hashlib.sha256(dataset_bytes).hexdigest()
    timings = {"indexed": [], "scan": []}
    checksums = {}
    for trial in range(REPEATS):
        order = ("indexed", "scan") if trial % 2 == 0 else ("scan", "indexed")
        for arm in order:
            count = 0
            start = time.perf_counter()
            for query in queries:
                matches = (lexicon.lookup(query) if arm == "indexed"
                           else scan_lookup(query, forms, by_id))
                count += len(matches)
            seconds = time.perf_counter() - start
            if count != total:
                raise AssertionError("timed query answer changed")
            checksums[arm] = count
            timings[arm].append(seconds)
    indexed = median(timings["indexed"])
    scanned = median(timings["scan"])
    gain = (scanned - indexed) / N_QUERIES
    return {
        "study": "WSD003-L", "kind": "fictional_lookup_component_microbenchmark",
        "python": sys.version.split()[0],
        "cpu_affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "lexicon_sha256": lexicon.source_sha256,
        "fixture_sha256": sha,
        "senses": len(senses), "queries": len(queries), "repeats": REPEATS,
        "seeds": SEED, "hit_count": total,
        "timings_s": timings,
        "median_indexed_s": indexed, "median_scan_s": scanned,
        "speedup_scan_over_indexed": scanned / indexed,
        "build_seconds": build_seconds,
        "estimated_build_break_even_queries": build_seconds / gain if gain > 0 else None,
        "checksums": checksums,
    }


def write(output):
    path = Path(output)
    if path.exists():
        raise FileExistsError("do not overwrite existing benchmark evidence")
    result = run()
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in
                      ("senses", "queries", "median_indexed_s", "median_scan_s",
                       "speedup_scan_over_indexed", "build_seconds",
                       "estimated_build_break_even_queries")}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    write(args.output)
