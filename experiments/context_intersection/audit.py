"""EXP036 independent original-receipt auditor with historical source pins.

Never silently rebenchmark or rewrite the stored raw times. Historical source
hashes are intentionally immutable across later optimization merges; the
current module will diverge from pre-change hashes after EXP036 promotion.
"""

import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark as reference

HERE = Path(__file__).resolve().parent
WORKLOADS = frozenset(("warm_four", "build_included_four", "oneoff_pair"))
ARMS = frozenset(("direct", "membership", "native"))
FIXTURE_DIGEST = "1255cbfcd6db0e80454c26193f184cb4c1f591674070cb4cbf8de7f92e1d0739"
FIXTURE_MODULE_DIGEST = "e7ff495ab8474f0355492edcb3947b9ac4687dd63181f2ce5e8bf668944b9fc1"
REFERENCE_DIGEST = "7d1b318c532217549aab6b83ce09e011c459984e04c5bbed6f5a1a9a8996f7bf"
ORIGINAL_CONTEXT_SETS = "e84f21d519955276c90a2db5f68acf53869bdf2b30e7fd0c67cbd86c9b749e7e"
SOURCE_SHA256 = {
    "EXP035": {
        "experiments/context_intersection/benchmark.py":
            "8c5e53e32d71351535ae312c4aac056387c1357dd91489e74db473731d98250d",
        "experiments/context_intersection/candidate.py":
            "ac9345cadc94343734980e16ae510e374028ea94a04959c87cdb2ef1168eef12",
        "src/tokenizer_engine/context_sets.py": ORIGINAL_CONTEXT_SETS,
    },
    "EXP036": {
        "experiments/context_intersection/benchmark.py":
            "4f67097fd52d31173b1d44cf71d9c0db05f1b66f24fe6f45be1e70884a8e5a7a",
        "experiments/context_intersection/candidate.py":
            "fd3efd04e7037359e036c3c792a00efa20e1f4fa4c2d08c02657c8f6f413dd2f",
        "src/tokenizer_engine/context_sets.py": ORIGINAL_CONTEXT_SETS,
    },
}
ORIGINAL_CHECKOUTS = {
    "EXP035": "13e77025f456a9d53ff249651f82b704b8aa3103",
    "EXP036": "0d9de8dd370b7413945fb3c6029753f38a2c735b",
}
ORIGINAL_RUNS = {"EXP035": 49371374222, "EXP036": 49371723927}
EXPECTED_JOB_IDS = {
    "EXP035": frozenset((151944783644, 151944784416)),
    "EXP036": frozenset((151946051862, 151946052366)),
}


def digest(obj):
    return hashlib.sha256(reference.canonical(obj)).hexdigest()


def audit_one(receipt, kind):
    """Check a frozen exact-checkout receipt independently of current code bytes."""
    if type(receipt) is not dict or receipt.get("study") != kind:
        raise ValueError("study label invalid")
    if receipt.get("commit") != ORIGINAL_CHECKOUTS[kind]:
        raise ValueError("unexpected historical checkout")
    if receipt.get("source_sha256") != SOURCE_SHA256[kind]:
        raise ValueError("historical source identities differ")
    if (receipt.get("protocol"), receipt.get("python")) != (1, "3.11.18"):
        raise ValueError("environment differs")
    if (type(receipt.get("hashseed")) is not str or
            receipt["hashseed"] not in ("0", "123")):
        raise ValueError("invalid fixed seed")
    affinity = receipt.get("affinity")
    if (type(affinity) is not list or len(affinity) != 2 or
            not all(type(x) is int and x >= 0 for x in affinity)
            or len(set(affinity)) != 2):
        raise ValueError("two-CPU affinity not proven")
    if receipt.get("fixture_sha256") != FIXTURE_DIGEST:
        raise ValueError("fixture identity mismatch")
    if receipt.get("fixture_module_sha256") != FIXTURE_MODULE_DIGEST:
        raise ValueError("original fixture source identity mismatch")
    if (receipt.get("context_count"), receipt.get("pair_count"),
            receipt.get("consumers"), receipt.get("reference_checks"),
            receipt.get("reference_sha256")) != (64, 256, 4, 512, REFERENCE_DIGEST):
        raise ValueError("parity or cohort metadata changed")

    rows = receipt.get("runs")
    if type(rows) is not dict or set(rows) != WORKLOADS:
        raise ValueError("incomplete benchmark scenarios")
    raw_archive = {}
    ratios = {}
    for case, row in rows.items():
        if type(row) is not dict or set(row) != {
            "raw_ns", "median_ns", "direct_over_native",
            "membership_over_native", "direct_over_membership"
        }:
            raise ValueError("arm summary changed")
        times = row["raw_ns"]
        if type(times) is not dict or set(times) != ARMS:
            raise ValueError("missing benchmark arm")
        for arm in ARMS:
            values = times[arm]
            if (type(values) is not list or len(values) != 9 or
                    not all(type(x) is int and x > 0 for x in values)):
                raise ValueError("invalid raw timing data")
        expected = {arm: statistics.median(times[arm]) for arm in ARMS}
        if row["median_ns"] != expected:
            raise ValueError("median does not match preserved raw timings")
        if (row["direct_over_native"] !=
                expected["direct"]/expected["native"] or
                row["membership_over_native"] !=
                expected["membership"]/expected["native"] or
                row["direct_over_membership"] !=
                expected["direct"]/expected["membership"]):
            raise ValueError("ratio mismatch")
        raw_archive[case] = times
        ratios[case] = (row["direct_over_native"],
                        row["membership_over_native"])
    if digest(raw_archive) != receipt.get("raw_timing_sha256"):
        raise ValueError("raw time digest mismatch")
    return ratios


def audit_bundle(bundle, kind):
    if (type(bundle) is not dict or bundle.get("study") != "EXP036" or
            bundle.get("run_id") != ORIGINAL_RUNS[kind]):
        raise ValueError("invalid experiment or run provenance")
    if kind == "EXP035":
        rows = bundle.get("receipts")
        if (bundle.get("original_study_label") != "EXP035" or
                bundle.get("kind") != "pre-rename-original-checkout"):
            raise ValueError("pre-rename provenance lost")
    else:
        rows = bundle.get("receipts")
        if (bundle.get("kind") != "preregistered-renamed-exact-checkout" or
                bundle.get("checkout") != ORIGINAL_CHECKOUTS[kind]):
            raise ValueError("exact renamed checkout missing")
    if type(rows) is not list or len(rows) != 2:
        raise ValueError("exactly both complete seeded receipts required")
    if frozenset(row.get("job_id") for row in rows) != EXPECTED_JOB_IDS[kind]:
        raise ValueError("GitHub jobs do not match original run")
    if set(row.get("receipt", {}).get("hashseed") for row in rows) != {
        "0", "123"
    }:
        raise ValueError("missing independent hash seed")
    return {
        row["receipt"]["hashseed"]: audit_one(row["receipt"], kind)
        for row in rows
    }


def audit_all():
    original = json.loads((HERE / "PRE_RENAME_036.json").read_text())
    qualified = json.loads((HERE / "RECEIPTS_036.json").read_text())
    historical = audit_bundle(original, "EXP035")
    accepted = audit_bundle(qualified, "EXP036")
    for seed, scenarios in accepted.items():
        if not (scenarios["warm_four"][1] > 1.05 and
                scenarios["build_included_four"][0] > 1.05):
            raise ValueError(f"qualified EXP036 gate failed for seed {seed}")
        if not scenarios["oneoff_pair"][0] < 1:
            raise ValueError(f"cold regression lost for seed {seed}")
    return {"pre_rename": historical, "official": accepted}


class OriginalReceiptAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary = json.loads((HERE / "RECEIPTS_036.json").read_text())
        cls.pre_rename = json.loads((HERE / "PRE_RENAME_036.json").read_text())

    def test_complete_source_pinned_original_and_official_receipts(self):
        actual = audit_all()
        self.assertEqual(set(actual["pre_rename"]), {"0", "123"})
        self.assertEqual(set(actual["official"]), {"0", "123"})

    def test_timing_mutation_rejected(self):
        x = copy.deepcopy(self.primary)
        x["receipts"][0]["receipt"]["runs"]["warm_four"]["raw_ns"]["native"][2] += 1
        with self.assertRaises(ValueError):
            audit_bundle(x, "EXP036")

    def test_median_mutation_rejected(self):
        x = copy.deepcopy(self.primary)
        x["receipts"][1]["receipt"]["runs"]["oneoff_pair"]["median_ns"]["native"] += 1
        with self.assertRaises(ValueError):
            audit_bundle(x, "EXP036")

    def test_checkout_source_or_feature_mutation_rejected(self):
        for field in ("commit", "source_sha256", "reference_sha256"):
            x = copy.deepcopy(self.primary)
            x["receipts"][0]["receipt"][field] = "forged"
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_bundle(x, "EXP036")

    def test_missing_arm_and_one_sample_rejected(self):
        x = copy.deepcopy(self.primary)
        del x["receipts"][0]["receipt"]["runs"]["warm_four"]["raw_ns"]["membership"]
        with self.assertRaises(ValueError):
            audit_bundle(x, "EXP036")
        x = copy.deepcopy(self.primary)
        x["receipts"][0]["receipt"]["runs"]["warm_four"]["raw_ns"]["native"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x, "EXP036")

    def test_mutated_seed_cpu_and_python_rejected(self):
        for field, value in (("hashseed", "99"), ("affinity", [0]),
                             ("python", "unknown")):
            x = copy.deepcopy(self.primary)
            x["receipts"][0]["receipt"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_bundle(x, "EXP036")

    def test_missing_original_run_seed_or_job_rejected(self):
        for column, value in (("run_id", 1), ("receipts", [])):
            x = copy.deepcopy(self.pre_rename)
            x[column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                audit_bundle(x, "EXP035")
        x = copy.deepcopy(self.pre_rename)
        x["receipts"][0]["job_id"] = 1
        with self.assertRaises(ValueError):
            audit_bundle(x, "EXP035")

    def test_original_pre_rename_corruption_rejected(self):
        x = copy.deepcopy(self.pre_rename)
        x["receipts"][0]["receipt"]["fixture_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            audit_bundle(x, "EXP035")

    def test_check_changed_current_source_does_not_invalidate_history(self):
        # The public optimized source now intentionally differs from original.
        original_hash = hashlib.sha256(
            (reference.ROOT/"src/tokenizer_engine/context_sets.py").read_bytes()
        ).hexdigest()
        self.assertNotEqual(original_hash, ORIGINAL_CONTEXT_SETS)
        self.assertEqual(len(audit_all()["official"]), 2)


if __name__ == "__main__":
    unittest.main()
