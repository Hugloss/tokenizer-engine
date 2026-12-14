"""EXP034 independent synthetic-receipt audit, preserving negative outcomes.

Historical strict-source audit intentionally fails on newer changed source
checkouts. This is the same provenance principle as the original EXP018 audit.
"""
import hashlib
import json
import math
from pathlib import Path
import statistics
import zlib

from benchmark import cohorts, freeze_hash, measure, signature

ROOT = Path(__file__).resolve().parents[2]
FROZEN_COMMIT = "6838d8d83e3b8f307e2819b879b293fe5f5d29f8"
BENCHMARK_SHA256 = "9da45086df2305ee776f8508db7b1a38365dc94fb7e47ebe842ce92ee757b110"
SOURCE_GIT_BLOBS = {
    "src/tokenizer_engine/stable_compound_rank.py": "b374c2f2c05ad5385f78b9b950832554d7d3046e",
    "src/tokenizer_engine/compounds.py": "e8cd302c06a05907dfda2910c6a80a129a260f49",
    "src/tokenizer_engine/utf8.py": "da130cb7bde58db63295dcc0fb86cdb9d96e1033",
}
COHORT_NAMES = ("sparse_mixed", "dense_repeated", "distinct_negative")

# Derived AFTER timing from the independently archived, unchanged raw receipt.
# This is an accidental-corruption check, not an external attestation/signature.
PAIR_MANIFEST = Path(__file__).with_name("PAIR_DIGESTS_034.json")


def require(ok, message):
    if not ok:
        raise ValueError("EXP034 receipt: " + message)


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def audit_data(receipt, *, check_sources=False, recompute=False):
    require(type(receipt) is dict, "root must be an object")
    require(receipt.get("experiment") == "EXP034", "experiment identity")
    require(receipt.get("source_commit") == FROZEN_COMMIT, "frozen source identity")
    require(receipt.get("script_sha256") == BENCHMARK_SHA256, "benchmark identity")
    require(receipt.get("seed") == 34034, "fixture seed")
    require(receipt.get("hashseed") == "0", "hash seed")
    require(receipt.get("affinity") == [0, 1], "required two-core affinity")
    require(receipt.get("rounds") == 9, "round budget")
    require(type(receipt.get("python")) is str
            and receipt["python"].startswith("3."), "Python version")
    require(type(receipt.get("arms")) is list
            and len(receipt["arms"]) == 3, "three frozen arms")

    if check_sources:
        actual = hashlib.sha256(
            (ROOT / "experiments/stable_score_reuse/benchmark.py").read_bytes()
        ).hexdigest()
        require(actual == BENCHMARK_SHA256, "checked-out benchmark changed")
        for path, digest in SOURCE_GIT_BLOBS.items():
            require(git_blob((ROOT / path).read_bytes()) == digest,
                    "checked-out source is not exact archived source: " + path)

    pair_manifest = json.loads(PAIR_MANIFEST.read_text(encoding="utf-8"))
    require(pair_manifest.get("experiment") == "EXP034" and
            pair_manifest.get("measurement_source_commit") == FROZEN_COMMIT and
            pair_manifest.get("checksum_kind") == "per-pair CRC32 ASCII canonical row",
            "timing checksum manifest identity")
    expected = pair_manifest.get("checksums")
    require(type(expected) is dict and set(expected) == set(COHORT_NAMES)
            and all(type(expected[name]) is list and
                    len(expected[name]) == 9 for name in COHORT_NAMES),
            "timing checksum manifest shape")
    checked_pairs = 0
    for expected_name, (name, model, words, lexicon), arm in zip(
            COHORT_NAMES, cohorts(), receipt["arms"]):
        require(name == expected_name and arm.get("name") == name,
                "arm identity or order")
        require(arm.get("lexicon_size") == len(lexicon), "lexicon size")
        require(arm.get("words") == len(words) == 64, "word sample budget")
        require(arm.get("fixture_sha256") == freeze_hash(lexicon, words),
                "source fixture digest")
        pairs = arm.get("raw_pairs")
        require(type(pairs) is list and len(pairs) == 9,
                "missing or extra paired timings")
        for i, row in enumerate(pairs):
            require(type(row) is dict and type(row.get("iteration")) is int
                    and row["iteration"] == i, "pair order")
            expected_order = ["default", "reuse"] if i % 2 == 0 else ["reuse", "default"]
            require(row.get("order") == expected_order, "method alternation")
            canonical = (
                f"{name}|{i}|{','.join(row['order'])}|"
                f"{row['default_ns']}|{row['reuse_ns']}\\n"
            )
            # Digest validation belongs after integer/type admission below.
            for key in ("default_ns", "reuse_ns"):
                require(type(row.get(key)) is int and row[key] > 0,
                        "missing or invalid raw timing " + key)
            actual_crc = f"{zlib.crc32(canonical.encode('ascii')) & 0xFFFFFFFF:08x}"
            require(actual_crc == expected[name][i], "raw pair checksum drift")
        a = statistics.median(row["default_ns"] for row in pairs)
        b = statistics.median(row["reuse_ns"] for row in pairs)
        require(arm.get("median_default_ns") == a, "default median arithmetic")
        require(arm.get("median_reuse_ns") == b, "reuse median arithmetic")
        require(type(arm.get("relative_speedup")) is float
                and math.isfinite(arm["relative_speedup"])
                and math.isclose(arm["relative_speedup"], a / b, rel_tol=1e-14),
                "relative speed arithmetic")
        require(arm.get("full_result_parity") is True,
                "full rank parity not verified")
        for key in ("source_edges", "default_atomic_evaluations",
                    "reused_atomic_evaluations"):
            require(type(arm.get(key)) is int and arm[key] >= 0,
                    "invalid work counter " + key)
        require(arm["default_atomic_evaluations"] == arm["source_edges"],
                "default source conversion count")
        require(arm["reused_atomic_evaluations"] <= arm["source_edges"],
                "reuse cannot cost more atomic conversions")
        if name == "distinct_negative":
            require(arm["reused_atomic_evaluations"] == arm["source_edges"],
                    "distinct negative control must have no reuse")
        if recompute:
            _, old = measure(model, words, False)
            _, new = measure(model, words, True)
            require(signature(old) == signature(new), "independent source/rank parity")
            require(sum(r.source_edge_count for r in old) == arm["source_edges"],
                    "source-edge count changed")
            require(sum(r.atomic_score_evaluations for r in new)
                    == arm["reused_atomic_evaluations"],
                    "reused atomic work count changed")
        checked_pairs += len(pairs)
    return {"arms": len(COHORT_NAMES), "pairs": checked_pairs,
            "source_checked": check_sources, "work_recomputed": recompute}


def audit_file(path=None, *, check_sources=False, recompute=False):
    chosen = Path(path) if path is not None else (
        ROOT / "experiments/stable_score_reuse/receipt_034.json"
    )
    return audit_data(json.loads(chosen.read_text(encoding="utf-8")),
                      check_sources=check_sources, recompute=recompute)


if __name__ == "__main__":
    print(audit_file(check_sources=True, recompute=True))
