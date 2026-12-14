"""Independent, original-source-pinned EXP039 evidence verifier.

This validates every raw paired observation, the frozen complete receipt,
fixture identity, scoring source, medians, negative outcomes and source-work
parity. It never silently accepts a different original receipt as EXP039.
"""
import hashlib
import json
import math
from pathlib import Path
import statistics

from experiments.stable_score_reuse.benchmark import cohorts, freeze_hash
from experiments.exact_beam_insertion.benchmark import public_identity, rank_key_call_count
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


ROOT = Path(__file__).resolve().parents[2]
FROZEN_COMMIT = "0118d2a8d93259b5df171be5420d811cc8f41082"
ORIGINAL_SHA256 = "9786e58833876f9fae44e9a103bb778c1af7b3ddbdbb510e402bb7f1dbcca172"
BENCHMARK_SHA256 = "eb5bdb0e12fdb6ea3a5a3667bebbcec50cfe46795a0afcbca49554a744a65f3f"
FIXTURE_SOURCE_SHA256 = "9da45086df2305ee776f8508db7b1a38365dc94fb7e47ebe842ce92ee757b110"
ORIGINAL_NAMES = ("sparse_mixed", "dense_repeated", "distinct_negative")
SOURCE_GIT_BLOBS = {
    "src/tokenizer_engine/stable_compound_rank.py": "86a05d9db92c28f72b9bdc442fdf3c1895f794aa",
    "src/tokenizer_engine/compounds.py": "e8cd302c06a05907dfda2910c6a80a129a260f49",
    "src/tokenizer_engine/utf8.py": "da130cb7bde58db63295dcc0fb86cdb9d96e1033",
    "experiments/exact_beam_insertion/benchmark.py": "452fc0c15a75dc6d83863ada8fc3ef8676954eb6",
    "experiments/stable_score_reuse/benchmark.py": "d774970a1a8a320c50e4e8bf5f296ba575ef1381",
    "tests/test_exact_beam_insertion.py": "e1aedb403bac45c00d0bb54b87b8d97249c73f05",
}


def check(condition, message):
    if not condition:
        raise ValueError("EXP039 receipt: " + message)


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def validate_sources():
    for path, expected in SOURCE_GIT_BLOBS.items():
        check(git_blob((ROOT / path).read_bytes()) == expected,
              "checked-out source blob drift: " + path)
    benchmark_bytes = (
        ROOT / "experiments/exact_beam_insertion/benchmark.py"
    ).read_bytes()
    fixture_bytes = (
        ROOT / "experiments/stable_score_reuse/benchmark.py"
    ).read_bytes()
    check(hashlib.sha256(benchmark_bytes).hexdigest() == BENCHMARK_SHA256,
          "benchmark SHA256 drift")
    check(hashlib.sha256(fixture_bytes).hexdigest() == FIXTURE_SOURCE_SHA256,
          "fixture source SHA256 drift")


def original_receipt_bytes(record):
    return (json.dumps(record, sort_keys=True, indent=2) + "\n").encode("utf-8")


def independent_pair_digest(name, round_index, order, a, b):
    # This reproduces the written canonical byte format separately from
    # the measured benchmark function. Original root SHA also pins all pairs.
    line = ("EXP039|" + name + "|" + str(round_index) + "|"
            + ",".join(order) + "|" + str(a) + "|" + str(b) + "\n")
    return hashlib.sha256(line.encode("ascii")).hexdigest()


def audit_data(record, *, strict_original=True, check_sources=False,
               recompute=False):
    check(type(record) is dict, "root must be an object")
    if strict_original:
        check(hashlib.sha256(original_receipt_bytes(record)).hexdigest()
              == ORIGINAL_SHA256, "frozen original receipt SHA256 mismatch")
    check(record.get("experiment") == "EXP039", "wrong experiment")
    check(record.get("source_commit") == FROZEN_COMMIT, "wrong measurement checkout")
    check(record.get("rounds") == 9, "round budget changed")
    check(record.get("seed") == 39039, "fictional fixture seed changed")
    check(record.get("hashseed") == "0", "hash seed changed")
    check(record.get("cpu_affinity") == [0, 1], "measured CPU affinity changed")
    check(record.get("python") == "3.11.18", "measured Python changed")
    check(type(record.get("platform")) is str and bool(record["platform"]),
          "missing platform")
    check(record.get("source") == {
        "benchmark_sha256": BENCHMARK_SHA256,
        "fixture_source_sha256": FIXTURE_SOURCE_SHA256,
    }, "source hash inventory changed")
    check(type(record.get("arms")) is list and len(record["arms"]) == 3,
          "exactly three original arms are required")
    if check_sources:
        validate_sources()
    checked_pairs = 0
    for target, (name, model, words, lexicon), arm in zip(
            ORIGINAL_NAMES, cohorts(), record["arms"]):
        check(target == name and arm.get("name") == name, "wrong cohort/order")
        check(arm.get("words") == len(words) == 64, "word sample budget changed")
        check(arm.get("lexicon_size") == len(lexicon), "lexicon size changed")
        check(arm.get("fixture_sha256") == freeze_hash(lexicon, words),
              "fixture digest changed")
        check(arm.get("all_full_public_results_equal") is True,
              "public result parity missing or false")
        check(type(arm.get("public_identity_sha256")) is str
              and len(arm["public_identity_sha256"]) == 64,
              "missing output identity")
        for field in ("source_edges", "examined_updates", "atomic_evaluations"):
            check(type(arm.get(field)) is int and arm[field] >= 0,
                  "missing or invalid source-work count: " + field)
        check(arm["atomic_evaluations"] == arm["source_edges"],
              "reference atomic score work count differs")
        kcounts = arm.get("representative_key_calls")
        check(type(kcounts) is dict and set(kcounts) == {"reference", "ordered"}
              and all(type(kcounts[k]) is int and kcounts[k] >= 0 for k in kcounts),
              "missing key-comparison work count")
        pairs = arm.get("raw_pairs")
        check(type(pairs) is list and len(pairs) == 9,
              "wrong number of original timing pairs")
        for i, row in enumerate(pairs):
            check(type(row) is dict and type(row.get("iteration")) is int
                  and row["iteration"] == i, "raw pair iteration/order")
            expected_order = ["reference", "ordered"] if i % 2 == 0 else [
                "ordered", "reference",
            ]
            check(row.get("order") == expected_order, "method alternation changed")
            for key in ("reference_ns", "ordered_ns"):
                check(type(row.get(key)) is int and row[key] > 0,
                      "invalid original timing: " + key)
            expected_hash = independent_pair_digest(
                name, i, row["order"], row["reference_ns"], row["ordered_ns"],
            )
            check(row.get("pair_sha256") == expected_hash,
                  "raw pair SHA256 drift")
        old_median = statistics.median(x["reference_ns"] for x in pairs)
        new_median = statistics.median(x["ordered_ns"] for x in pairs)
        check(arm.get("median_reference_ns") == old_median,
              "reference median arithmetic")
        check(arm.get("median_ordered_ns") == new_median,
              "ordered median arithmetic")
        speedup = arm.get("relative_speedup")
        check(type(speedup) is float and math.isfinite(speedup)
              and math.isclose(speedup, old_median / new_median, rel_tol=1e-14),
              "speedup arithmetic")
        checked_pairs += len(pairs)
        if recompute:
            original = tuple(compile_stable_compound_rank(model, word)
                             for word in words)
            optimized = tuple(compile_stable_compound_rank(
                model, word, beam_strategy="ordered") for word in words)
            check(original == optimized, "independent exact result mismatch")
            check(public_identity(original) == arm["public_identity_sha256"],
                  "original public output digest mismatch")
            check(sum(x.source_edge_count for x in original) == arm["source_edges"],
                  "independent source edge count mismatch")
            check(sum(x.examined_updates for x in original) == arm["examined_updates"],
                  "independent DP count mismatch")
            check(sum(x.atomic_score_evaluations for x in original)
                  == arm["atomic_evaluations"], "independent atomic work mismatch")
            a, aa = rank_key_call_count(model, words[0], "reference")
            b, bb = rank_key_call_count(model, words[0], "ordered")
            check(aa == bb, "representative public rank mismatch")
            check({"reference": a, "ordered": b} == kcounts,
                  "representative key-work count mismatch")
    return {
        "verified_arms": 3, "verified_original_pairs": checked_pairs,
        "strict_original_sha": strict_original, "checked_source_blobs": check_sources,
        "recomputed_public_evidence": recompute,
    }


def audit_file(path=None, *, check_sources=False, recompute=False):
    source = (Path(path) if path is not None
              else ROOT / "experiments/exact_beam_insertion/receipt_039.json")
    original_bytes = source.read_bytes()
    check(hashlib.sha256(original_bytes).hexdigest() == ORIGINAL_SHA256,
          "archived receipt byte SHA256 mismatch")
    return audit_data(json.loads(original_bytes), strict_original=True,
                      check_sources=check_sources, recompute=recompute)


if __name__ == "__main__":
    print(audit_file(check_sources=True, recompute=True))
