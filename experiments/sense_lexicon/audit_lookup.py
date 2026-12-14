"""Audit WSD003-L static lookup timings without pretending to replay wall time.

Verifies the archived source fingerprint, cohort identity, all paired timing
arithmetic and exact per-query answers. Timing itself remains an observation.
"""

import hashlib
import json
import math
from pathlib import Path
from statistics import median

from benchmark_lookup import fixture, N_QUERIES, N_SENSES, REPEATS, SEED, scan_lookup
from tokenizer_engine.sense_lexicon import SenseLexicon


ARCHIVE_SHA256 = "b6d79d3c0a92d4d5c7e00eb8666f06bc250d09517489e39caa54f99340425baa"
BENCHMARK_SHA256 = "14590a7302067555e532109f9a251423ecac1d0d59314452b52dfa4d4bc202cb"
FIXTURE_SHA256 = "d60c56682dc90f9ad0b5cc6c07d058a4747d7275f5f99ea7d83f72ba796218d0"
LEXICON_SHA256 = "6e5aab4619ad75b4d9d9e0662c75a19448402396bfc53a0e00bdfc54779a644b"


def audit(path):
    archive = Path(path).read_bytes()
    if hashlib.sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("lookup receipt SHA-256 mismatch")
    try:
        report = json.loads(archive)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("invalid lookup receipt") from exc
    if (report.get("study") != "WSD003-L" or report.get("senses") != N_SENSES or
            report.get("queries") != N_QUERIES or report.get("repeats") != REPEATS or
            report.get("seeds") != SEED or report.get("hit_count") != 7500):
        raise ValueError("changed preregistered dataset identity")
    source_path = Path(__file__).with_name("benchmark_lookup.py")
    if (hashlib.sha256(source_path.read_bytes()).hexdigest() != BENCHMARK_SHA256 or
            report.get("source_sha256") != BENCHMARK_SHA256 or
            report.get("fixture_sha256") != FIXTURE_SHA256 or
            report.get("lexicon_sha256") != LEXICON_SHA256):
        raise ValueError("benchmark or fixture source identity mismatch")
    senses, forms, queries = fixture()
    by_id = {x.sense_id: x for x in senses}
    data = json.dumps({
        "records": [s.sense_id for s in senses], "queries": queries,
    }, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if hashlib.sha256(data).hexdigest() != FIXTURE_SHA256:
        raise ValueError("fixture generation differs")
    lexicon = SenseLexicon(senses, forms, ())
    if lexicon.source_sha256 != LEXICON_SHA256:
        raise ValueError("lexicon generation differs")
    answer_count = 0
    for q in queries:
        old = scan_lookup(q, forms, by_id)
        new = lexicon.lookup(q)
        if old != new:
            raise ValueError("lookup results differ from full scan")
        answer_count += len(new)
    if answer_count != report["hit_count"] or report.get("checksums") != {
            "scan": answer_count, "indexed": answer_count}:
        raise ValueError("missing or altered answer checksums")
    metrics = report.get("timings_s", {})
    if set(metrics) != {"indexed", "scan"}:
        raise ValueError("missing benchmark arm")
    for arm in metrics:
        values = metrics[arm]
        if (len(values) != REPEATS or
                any(type(value) not in (int, float) or not math.isfinite(value) or
                    value <= 0 for value in values)):
            raise ValueError("bad timing receipt data")
    indexed, scanned = median(metrics["indexed"]), median(metrics["scan"])
    gain = (scanned - indexed) / N_QUERIES
    if not all(math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12) for a, b in (
        (report["median_indexed_s"], indexed),
        (report["median_scan_s"], scanned),
        (report["speedup_scan_over_indexed"], scanned / indexed),
        (report["estimated_build_break_even_queries"],
         report["build_seconds"] / gain if gain > 0 else None),
    ) if a is not None and b is not None):
        raise ValueError("invalid recorded timing arithmetic")
    if (report.get("cpu_affinity") != [0, 1] or
            type(report.get("build_seconds")) not in (int, float) or
            not math.isfinite(report["build_seconds"]) or report["build_seconds"] <= 0):
        raise ValueError("unexpected hardware affinity or build timing")
    return {"audited": True, "queries": len(queries), "matched": answer_count,
            "median_speedup": scanned / indexed, "build_seconds": report["build_seconds"],
            "break_even_queries": report["estimated_build_break_even_queries"]}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt")
    args = parser.parse_args()
    print(json.dumps(audit(args.receipt), sort_keys=True))
