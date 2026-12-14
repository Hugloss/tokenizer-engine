"""EXP019 authored, reproducible callback-reuse component benchmark.

Explicitly measures selected marker-free route operations, NOT a trained tokenizer,
Swedish boundary F1, causal LM inference or real lexical labels.

Use: PYTHONPATH=src python experiments/route_session/benchmark.py --output /tmp/exp019.json
Source identity hashes and all paired observations are stored in the receipt.
"""

from argparse import ArgumentParser
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import time

# The benchmark only imports public tokenizer primitives. The original source
# tree is not rewritten or vendored into an experiment.
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_decision
from tokenizer_engine.route_session import RouteReuseSession


ROOTS = (
    "skog", "skogs", "väg", "snö", "vind", "kraft", "hav", "säng", "rum",
    "dörr", "golv", "tak", "fot", "boll", "bok", "hylla", "natt",
    "ljus", "tid", "plan", "arbete", "arbets", "plats", "skola",
    "barn", "familj", "hus", "bil", "tåg", "strand", "sand",
    "sten", "berg", "vatten", "fall", "röd", "grön",
)
DEPTHS = (1, 3, 8, 16)
TRIALS = 9
WORD_COUNT = 313


class CountingCodec:
    """Authored reversible ID pieces; optional artificial CPU-expensive path."""

    def __init__(self, *, work: int):
        self.pieces = {word: 2000 + i for i, word in enumerate(ROOTS)}
        self.inverse = {code: word.encode("utf-8") for word, code in self.pieces.items()}
        self.work = work
        self.encode_calls = 0
        self.decode_calls = 0

    def _cpu(self, value: bytes):
        for _ in range(self.work):
            value = hashlib.sha256(value).digest()

    def encode(self, text: str):
        self.encode_calls += 1
        self._cpu(text.encode("utf-8"))
        return ([self.pieces[text]] if text in self.pieces
                else [1000 + b for b in text.encode("utf-8")])

    def decode(self, ids: list[int]) -> str:
        self.decode_calls += 1
        self._cpu(repr(ids).encode("ascii"))
        parts = [self.inverse[token] if token in self.inverse
                 else bytes((token - 1000,)) for token in ids]
        return b"".join(parts).decode("utf-8")


def make_decisions():
    splitter = CompoundTokenizer({word: 100 for word in ROOTS})
    entries = []
    for i in range(WORD_COUNT):
        # 313 deterministic, independently authored synthetic combinations.
        # The second index rotates per full 37-word cycle for distinct pairs.
        word = ROOTS[i % len(ROOTS)] + ROOTS[(i * 13 + i // len(ROOTS)) % len(ROOTS)]
        snapshot = prepare_compound(splitter, word)
        entries.append((word, tuple(snapshot.decision_top_k(k) for k in DEPTHS)))
    if len(entries) != WORD_COUNT or len({w for w, _ in entries}) != WORD_COUNT:
        raise AssertionError("authored input count and uniqueness changed")
    return tuple(entries)


def selected_decisions(entries, depth_count: int):
    if depth_count == 4:
        return entries
    if depth_count == 1:
        return tuple((word, (decisions[1],)) for word, decisions in entries)
    raise ValueError("depth_count must be 1 (cold k=3) or 4 (reuse)")


def route_signature(route):
    # All public evidence fields except original dataclass object pointers.
    return (route.word, list(route.ids), list(route.whole_ids), route.source,
            route.reason, route.saved_tokens, route.protected_known_word,
            route.lexical_collision, route.encoder_calls, route.encoder_cache_hits,
            route.decoder_calls, [
                [list(candidate.surfaces), list(candidate.ids), candidate.exact,
                 candidate.outcome] for candidate in route.candidates
            ])


def run_arm(selected, *, reuse: bool, cpu_work: int, save_routes: bool = False):
    routes = [] if save_routes else None
    h = hashlib.sha256()
    calls = {"encode": 0, "decode": 0, "encode_hits": 0, "decode_hits": 0,
             "skipped": 0}
    for word, decisions in selected:
        codec = CountingCodec(work=cpu_work)
        session = RouteReuseSession(word, codec.encode, codec.decode) if reuse else None
        for decision in decisions:
            route = (session.route(decision) if session is not None
                     else route_decision(decision, codec.encode, codec.decode))
            if route.word != word:
                raise AssertionError("source word mismatch")
            if save_routes:
                routes.append(route)
            # Signature construction costs apply identically to both arms.
            h.update(json.dumps(route_signature(route), separators=(",", ":"),
                                ensure_ascii=False).encode("utf-8"))
            h.update(b"\n")
        calls["encode"] += codec.encode_calls
        calls["decode"] += codec.decode_calls
        if session is not None:
            stats = session.stats
            if (stats.encoder_calls, stats.decoder_calls) != (
                    codec.encode_calls, codec.decode_calls):
                raise AssertionError("physical callback counts inconsistent")
            calls["encode_hits"] += stats.encoder_cache_hits
            calls["decode_hits"] += stats.decoder_cache_hits
            calls["skipped"] += stats.skipped_admissions
    return {"signature_sha256": h.hexdigest(), "calls": calls, "routes": routes}


def checked_case(entries, *, cpu_work: int, depth_count: int):
    selected = selected_decisions(entries, depth_count)
    a = run_arm(selected, reuse=False, cpu_work=cpu_work, save_routes=True)
    b = run_arm(selected, reuse=True, cpu_work=cpu_work, save_routes=True)
    if a["routes"] != b["routes"] or a["signature_sha256"] != b["signature_sha256"]:
        raise AssertionError("candidate routing, byte parity or evidence differed")
    if depth_count == 4 and b["calls"]["encode"] >= a["calls"]["encode"]:
        raise AssertionError("the repeated-arm callback-reuse control did not improve")
    return {name: {k: v for k, v in result.items() if k != "routes"}
            for name, result in (("direct", a), ("reuse", b))}


def timed_arm(selected, *, reuse: bool, cpu_work: int):
    start = time.perf_counter_ns()
    run_arm(selected, reuse=reuse, cpu_work=cpu_work)
    return time.perf_counter_ns() - start


def scenario(entries, *, label: str, cpu_work: int, depth_count: int):
    selected = selected_decisions(entries, depth_count)
    control = checked_case(entries, cpu_work=cpu_work, depth_count=depth_count)
    observations = []
    for pair in range(TRIALS):
        order = ("direct", "reuse") if pair % 2 == 0 else ("reuse", "direct")
        time_ns = {}
        for arm in order:
            time_ns[arm] = timed_arm(
                selected, reuse=(arm == "reuse"), cpu_work=cpu_work)
        observations.append({"pair": pair, "order": list(order),
                             "direct_ns": time_ns["direct"],
                             "reuse_ns": time_ns["reuse"]})
    d = statistics.median(x["direct_ns"] for x in observations)
    r = statistics.median(x["reuse_ns"] for x in observations)
    return {
        "scenario": label, "cpu_digest_iterations": cpu_work,
        "decisions_per_arm": len(selected) * depth_count,
        "preflight": control, "timings": observations,
        "median_direct_ns": d, "median_reuse_ns": r,
        "observations_sha256": hashlib.sha256(
            json.dumps(observations, sort_keys=True,
                       separators=(",", ":")).encode("utf-8")).hexdigest(),
        "median_speedup": d / r,
        "improved": r < d,
    }


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args(argv)
    allowed = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
    cpus = allowed[:2]
    if len(cpus) != 2:
        raise RuntimeError("two CPU cores must be available; no unqualified benchmark")
    os.sched_setaffinity(0, cpus)
    gc.collect()
    prepared = make_decisions()
    scenarios = [
        scenario(prepared, label="cheap_repeat_k1_3_8_16", cpu_work=0, depth_count=4),
        scenario(prepared, label="deliberately_heavy_repeat_k1_3_8_16",
                 cpu_work=48, depth_count=4),
        scenario(prepared, label="cold_single_k3", cpu_work=0, depth_count=1),
    ]
    sources = (
        "src/tokenizer_engine/route_session.py",
        "src/tokenizer_engine/compound_routing.py",
        "src/tokenizer_engine/compound_snapshot.py",
        "src/tokenizer_engine/compounds.py",
        "experiments/route_session/benchmark.py",
    )
    receipt = {
        "schema_version": 1, "experiment": "EXP019",
        "environment": {
            "python": sys.version.split()[0], "platform": platform.platform(),
            "hashseed": os.environ.get("PYTHONHASHSEED", "<not set>"),
            "cpu_affinity": cpus, "timing_unit": "nanoseconds",
        },
        "workload": {
            "source": "independently authored toy roots; NOT real Swedish gold",
            "root_count": len(ROOTS), "word_count": WORD_COUNT,
            "depths": list(DEPTHS), "paired_rounds": TRIALS,
            "lexical_decisions_built_once_per_word": True,
        },
        "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                          for name in sources},
        "scenarios": scenarios,
        "limits": [
            "Counts are codec callback operations, not end-to-end tokenizer or LM inference.",
            "Cold single-call result, whether positive or negative, is retained.",
            "Slow codec does synthetic SHA-256 work, not neural tokenizer inference.",
            "Source and receipt are for one run only; rerun before claiming reproducibility.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, sort_keys=True, indent=2,
                                      ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({row["scenario"]: {
        "median_speedup": row["median_speedup"], "improved": row["improved"],
        "encoder_calls_direct": row["preflight"]["direct"]["calls"]["encode"],
        "encoder_calls_reuse": row["preflight"]["reuse"]["calls"]["encode"],
    } for row in scenarios}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
