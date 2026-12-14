"""EXP046 independent source- and original-byte-pinned component auditor.

Verifies every original paired observation (including nonmedians), whole
receipt SHA256, exact Git source blobs, unchanged fixture identities,
work counters, negative controls and public output after independent replay.
"""
import hashlib
import json
import math
from pathlib import Path
import statistics

from experiments.stable_score_reuse.benchmark import cohorts, freeze_hash
from experiments.exact_prefix_keys.benchmark import public_identity, key_function_calls
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank


ROOT = Path(__file__).resolve().parents[2]
MEASURED_SOURCE = "0611e07c05d4080960e3904e02ab13b2ba4d7f4f"
ORIGINAL_RECEIPT_SHA256 = "566444b43eee7af7a8fe340b05eb449f81c5f88f82508e8e2312ea4f571efc24"
BENCHMARK_SHA256 = "7e5a2d3b94e43acd0196eaf3d03e1cc6a3b10441b12182c17f01236c745de2ca"
FIXTURE_SHA256 = "9da45086df2305ee776f8508db7b1a38365dc94fb7e47ebe842ce92ee757b110"
ORIGINAL_ARMS = ("sparse_mixed", "dense_repeated", "distinct_negative")
SOURCE_GIT_BLOBS = {
    "src/tokenizer_engine/stable_compound_rank.py": "4fc1c6f7252adf46e1c6c59b2219f486cb598e66",
    "src/tokenizer_engine/compounds.py": "e8cd302c06a05907dfda2910c6a80a129a260f49",
    "src/tokenizer_engine/utf8.py": "da130cb7bde58db63295dcc0fb86cdb9d96e1033",
    "tests/test_incremental_rank_keys.py": "52eefc08a1d64fc7bb84ccf66693cc15a071effd",
    "experiments/exact_prefix_keys/benchmark.py": "0a5d2cf5f9cdc0e803053ff28531aac4c2631650",
    "experiments/stable_score_reuse/benchmark.py": "d774970a1a8a320c50e4e8bf5f296ba575ef1381"
} 
# Python's source declaration is deliberately a literal path -> Git blob map.


def require(condition, message):
    if not condition:
        raise ValueError("EXP046 evidence: " + message)


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def validate_sources():
    for path, digest in SOURCE_GIT_BLOBS.items():
        require(git_blob((ROOT / path).read_bytes()) == digest,
                "measured source blob mismatch: " + path)
    require(hashlib.sha256(
        (ROOT / "experiments/exact_prefix_keys/benchmark.py").read_bytes()
    ).hexdigest() == BENCHMARK_SHA256, "benchmark frozen SHA256 mismatch")
    require(hashlib.sha256(
        (ROOT / "experiments/stable_score_reuse/benchmark.py").read_bytes()
    ).hexdigest() == FIXTURE_SHA256, "original cohort source changed")


def canonical_original(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def independent_pair_hash(name, index, order, original_ns, new_ns):
    text = ("EXP046|" + name + "|" + str(index) + "|" + ",".join(order)
            + "|" + str(original_ns) + "|" + str(new_ns) + "\n")
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def audit_data(value, *, strict_original=True, check_sources=False,
               recompute=False):
    require(type(value) is dict, "root must be an object")
    if strict_original:
        require(hashlib.sha256(canonical_original(value)).hexdigest()
                == ORIGINAL_RECEIPT_SHA256, "original complete receipt digest mismatch")
    require(value.get("experiment") == "EXP046", "experiment identity")
    require(value.get("source_commit") == MEASURED_SOURCE, "measured checkout")
    require(value.get("seed") == 46046 and value.get("rounds") == 9,
            "seed/round budget")
    require(value.get("hashseed") == "0" and value.get("cpu_affinity") == [0, 1],
            "two-core affinity/hashseed")
    require(value.get("python") == "3.11.18", "Python version changed")
    require(type(value.get("platform")) is str and bool(value["platform"]),
            "platform identity missing")
    require(value.get("source") == {
        "benchmark_sha256": BENCHMARK_SHA256,
        "fixture_source_sha256": FIXTURE_SHA256,
    }, "source/fixture digest changed")
    require(type(value.get("arms")) is list and len(value["arms"]) == 3,
            "exact three original arms")
    if check_sources:
        validate_sources()
    checked = 0
    for target, (name, model, words, lexicon), arm in zip(
            ORIGINAL_ARMS, cohorts(), value["arms"], strict=True):
        require(target == name and type(arm) is dict
                and arm.get("name") == name, "arm order")
        require(arm.get("words") == len(words) == 64, "word sample budget")
        require(arm.get("lexicon_size") == len(lexicon), "source lexicon")
        require(arm.get("fixture_sha256") == freeze_hash(lexicon, words),
                "frozen fixture digest")
        require(arm.get("full_public_identity_equal") is True,
                "complete public output equality missing")
        require(type(arm.get("public_identity_sha256")) is str
                and len(arm["public_identity_sha256"]) == 64,
                "source public output identity")
        for field in ("source_edges", "examined_updates", "atomic_evaluations"):
            require(type(arm.get(field)) is int and arm[field] >= 0,
                    "invalid source-work counter: " + field)
        require(arm["source_edges"] == arm["atomic_evaluations"],
                "default original atomic conversion count changed")
        counts = arm.get("representative_rank_function_calls")
        require(type(counts) is dict
                and set(counts) == {"ordered", "ordered_prefix_keys"}
                and all(type(v) is int and v >= 0 for v in counts.values()),
                "original rank-key diagnostic missing")
        pairs = arm.get("raw_pairs")
        require(type(pairs) is list and len(pairs) == 9,
                "nine original timing pairs required")
        for i, row in enumerate(pairs):
            order = (["ordered", "ordered_prefix_keys"] if i % 2 == 0
                     else ["ordered_prefix_keys", "ordered"])
            require(type(row) is dict and type(row.get("iteration")) is int
                    and row["iteration"] == i and row.get("order") == order,
                    "alternating pair identity")
            for key in ("ordered_ns", "prefix_ns"):
                require(type(row.get(key)) is int and row[key] > 0,
                        "original raw timing invalid: " + key)
            require(row.get("pair_sha256") == independent_pair_hash(
                name, i, order, row["ordered_ns"], row["prefix_ns"]),
                "raw timing SHA256 drift")
        a = statistics.median(x["ordered_ns"] for x in pairs)
        b = statistics.median(x["prefix_ns"] for x in pairs)
        require(arm.get("median_ordered_ns") == a and
                arm.get("median_prefix_ns") == b, "medians modified")
        speedup = arm.get("incremental_speedup")
        require(type(speedup) is float and math.isfinite(speedup)
                and math.isclose(speedup, a / b, rel_tol=1e-14),
                "incremental speedup arithmetic")
        checked += len(pairs)
        if recompute:
            original = tuple(
                compile_stable_compound_rank(model,word,beam_strategy="ordered")
                for word in words
            )
            candidate = tuple(
                compile_stable_compound_rank(
                    model,word,beam_strategy="ordered_prefix_keys")
                for word in words
            )
            require(original == candidate, "full independent output equality")
            require(public_identity(original) == arm["public_identity_sha256"],
                    "full source public output SHA256 mismatch")
            require(sum(x.source_edge_count for x in original) == arm["source_edges"],
                    "source-edge count changed")
            require(sum(x.examined_updates for x in original)
                    == arm["examined_updates"], "DP expansion count changed")
            require(sum(x.atomic_score_evaluations for x in original)
                    == arm["atomic_evaluations"], "atomic count changed")
            actual_old, one_old = key_function_calls(model, words[0], "ordered")
            actual_new, one_new = key_function_calls(
                model, words[0], "ordered_prefix_keys")
            require(one_old == one_new, "instrumented public source changed")
            require({"ordered": actual_old, "ordered_prefix_keys": actual_new}
                    == counts, "rank-key diagnostics changed")
    require(value["arms"][1]["incremental_speedup"] >= 1.05,
            "original dense admission threshold not satisfied")
    require(value["arms"][0]["incremental_speedup"] < 0.97,
            "original sparse regression/control not preserved")
    return {"arms":3,"original_pairs":checked,"strict_sha":strict_original,
            "source_checked":check_sources,"recomputed_public":recompute,
            "dense_gate_passed":True,"default_promoted":False}


def audit_file(path=None, *, check_sources=False, recompute=False):
    source = (Path(path) if path is not None
              else ROOT / "experiments/exact_prefix_keys/receipt_046.json")
    original_bytes = source.read_bytes()
    require(hashlib.sha256(original_bytes).hexdigest() == ORIGINAL_RECEIPT_SHA256,
            "original receipt bytes changed")
    return audit_data(json.loads(original_bytes),strict_original=True,
                      check_sources=check_sources,recompute=recompute)


if __name__ == "__main__":
    print(audit_file(check_sources=True,recompute=True))
