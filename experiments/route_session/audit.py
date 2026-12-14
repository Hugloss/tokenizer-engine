"""Independent EXP019 receipt arithmetic, identity and completeness auditor.

This is NOT a second tokenizer model. The auditor validates every original
paired timing field, experiment controls, model-free callback claims and source
hashes; it cannot establish that an authored synthetic codec generalizes.
"""

from argparse import ArgumentParser
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[2]
SOURCES = (
    "src/tokenizer_engine/route_session.py",
    "src/tokenizer_engine/compound_routing.py",
    "src/tokenizer_engine/compound_snapshot.py",
    "src/tokenizer_engine/compounds.py",
    "experiments/route_session/benchmark.py",
)
LABELS = (
    "cheap_repeat_k1_3_8_16",
    "deliberately_heavy_repeat_k1_3_8_16",
    "cold_single_k3",
)


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_receipt(path: Path):
    return json.loads(path.read_text(encoding="utf-8"),
                      object_pairs_hook=unique_pairs)


def _require(flag, message):
    if not flag:
        raise ValueError(message)


def _valid_sha(text):
    return type(text) is str and re.fullmatch(r"[a-f0-9]{64}", text) is not None


def audit_receipt(raw: dict, *, source_root: Path = ROOT,
                  check_sources: bool = True):
    _require(type(raw) is dict, "receipt must be an object")
    _require(raw.get("schema_version") == 1 and raw.get("experiment") == "EXP019",
             "unsupported EXP019 receipt version")
    env = raw.get("environment")
    _require(type(env) is dict and type(env.get("cpu_affinity")) is list
             and len(env["cpu_affinity"]) == 2
             and all(type(x) is int and x >= 0 for x in env["cpu_affinity"])
             and env["cpu_affinity"][0] != env["cpu_affinity"][1],
             "EXP019 requires two actual CPU affinity cores")
    _require(env.get("timing_unit") == "nanoseconds",
             "timing unit not nanoseconds")
    meta = raw.get("workload")
    _require(type(meta) is dict and meta.get("source", "").startswith("independently authored")
             and meta.get("word_count") == 313 and meta.get("root_count") == 37
             and meta.get("depths") == [1, 3, 8, 16]
             and meta.get("paired_rounds") == 9
             and meta.get("lexical_decisions_built_once_per_word") is True,
             "EXP019 frozen workload changed")
    source_hashes = raw.get("source_sha256")
    _require(type(source_hashes) is dict and set(source_hashes) == set(SOURCES)
             and all(_valid_sha(value) for value in source_hashes.values()),
             "source provenance incomplete or malformed")
    if check_sources:
        for name in SOURCES:
            actual = hashlib.sha256((source_root / name).read_bytes()).hexdigest()
            _require(actual == source_hashes[name],
                     f"byte-identity source mismatch: {name}")
    scenarios = raw.get("scenarios")
    _require(type(scenarios) is list and len(scenarios) == len(LABELS),
             "expected three frozen scenarios")
    audit = {}
    for index, row in enumerate(scenarios):
        label = LABELS[index]
        _require(type(row) is dict and row.get("scenario") == label,
                 "scenario missing, reordered or misnamed")
        _require(type(row.get("cpu_digest_iterations")) is int
                 and row["cpu_digest_iterations"] == (48 if index == 1 else 0),
                 "unfrozen codec cost")
        expected_decisions = 313 * (1 if index == 2 else 4)
        _require(row.get("decisions_per_arm") == expected_decisions,
                 "wrong decisions per arm")
        preflight = row.get("preflight")
        _require(type(preflight) is dict and set(preflight) == {"direct", "reuse"},
                 "missing preflight results")
        left, right = preflight["direct"], preflight["reuse"]
        for name, result in preflight.items():
            _require(type(result) is dict and _valid_sha(result.get("signature_sha256")),
                     f"{name}: route signature not saved")
            calls = result.get("calls")
            _require(type(calls) is dict and set(calls) ==
                     {"encode", "decode", "encode_hits", "decode_hits", "skipped"}
                     and all(type(v) is int and v >= 0 for v in calls.values()),
                     f"{name}: corrupt callback counters")
        _require(left["signature_sha256"] == right["signature_sha256"],
                 "different selected routes / UTF-8 reconstructions")
        _require(left["calls"]["encode_hits"] == 0
                 and left["calls"]["decode_hits"] == 0,
                 "uncached baseline unexpectedly reports session hits")
        if index != 2:
            _require(right["calls"]["encode"] < left["calls"]["encode"]
                     and right["calls"]["decode"] < left["calls"]["decode"],
                     "repeated same-codec callback work was not reduced")
            _require(right["calls"]["encode_hits"] > 0
                     and right["calls"]["decode_hits"] > 0,
                     "reusable callback work not externally observable")
        else:
            _require(right["calls"]["encode"] == left["calls"]["encode"]
                     and right["calls"]["decode"] == left["calls"]["decode"],
                     "cold one-shot arm incorrectly claims cross-call savings")
        observations = row.get("timings")
        _require(type(observations) is list and len(observations) == 9,
                 "missing raw paired timings")
        for idx, pair in enumerate(observations):
            _require(type(pair) is dict and set(pair) ==
                     {"pair", "order", "direct_ns", "reuse_ns"}
                     and type(pair["pair"]) is int and pair["pair"] == idx
                     and pair["order"] ==
                     (["direct", "reuse"] if idx % 2 == 0 else ["reuse", "direct"])
                     and type(pair["direct_ns"]) is int and pair["direct_ns"] > 0
                     and type(pair["reuse_ns"]) is int and pair["reuse_ns"] > 0,
                     f"paired timing {idx} corrupt")
        original_digest = hashlib.sha256(json.dumps(
            observations, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        _require(row.get("observations_sha256") == original_digest,
                 "individual raw timing corruption, even when median unchanged")
        direct_median = statistics.median(p["direct_ns"] for p in observations)
        reused_median = statistics.median(p["reuse_ns"] for p in observations)
        _require(row.get("median_direct_ns") == direct_median
                 and row.get("median_reuse_ns") == reused_median,
                 "median does not match raw observations")
        speedup = direct_median / reused_median
        _require(type(row.get("median_speedup")) in (float, int)
                 and math.isfinite(row["median_speedup"])
                 and math.isclose(row["median_speedup"], speedup, rel_tol=1e-12)
                 and row.get("improved") is (reused_median < direct_median),
                 "misreported speedup / outcome")
        audit[label] = {
            "raw_pairs": 9, "median_direct_ns": direct_median,
            "median_reuse_ns": reused_median,
            "speedup": speedup, "improved": reused_median < direct_median,
            "underlying_encoder_calls_direct": left["calls"]["encode"],
            "underlying_encoder_calls_reuse": right["calls"]["encode"],
        }
    return audit


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("receipt", type=Path)
    cli.add_argument("--root", type=Path, default=ROOT)
    args = cli.parse_args(argv)
    print(json.dumps(audit_receipt(read_receipt(args.receipt),
                                   source_root=args.root),
                     sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
