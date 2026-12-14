"""Independent source/output and raw-timing receipt audit for EXP032."""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark

HERE = Path(__file__).resolve().parent

# These identities are from the ORIGINAL exact-checkout timing receipts.
# The receipts describe historical source, not a promise that later public
# implementations retain the same file bytes. Never compare a completed
# historical receipt to a mutable `main` source hash.
FROZEN_SOURCE_SHA256 = {
    "experiments/context_set_reuse/benchmark.py":
        "e7ff495ab8474f0355492edcb3947b9ac4687dd63181f2ce5e8bf668944b9fc1",
    "src/tokenizer_engine/context_features.py":
        "2d3e80866d904f3b5316be081905efb10e8874dee55f28bc13631beb13459624",
    "src/tokenizer_engine/context_sets.py":
        "e84f21d519955276c90a2db5f68acf53869bdf2b30e7fd0c67cbd86c9b749e7e",
}
FROZEN_SOURCE_COMMITS = frozenset({
    "5d3ffd8ef7ebf31270ff5a408a92f549c4015346",
    "1f26430786b621ebbff1acb03180321d1d2074e1",
    "3aeadc65ba65a6f11100acf7f35eb7176f4ff4f1",
    "09b37e1bd891c390978ab895765e9c67f381b142",
    "a2bcc2fdca555f2abc4eeb22ae8bf5ea48362dae",
    "a1cfbf510773c03415129d6f7fa6fecfe2622db4",
    "457bd44b1b72dacb9560ad5bfa7dcb58ccd8abd0",
})


def digest(obj):
    return hashlib.sha256(benchmark.canonical(obj)).hexdigest()


def audit(receipt):
    if not isinstance(receipt, dict) or receipt.get("study") != "EXP032":
        raise ValueError("invalid study")
    if receipt.get("protocol") != 1 or receipt.get("seed") != 142032:
        raise ValueError("protocol changed")
    if receipt.get("hashseed") != "0":
        raise ValueError("unexpected Python hash seed")
    if type(receipt.get("affinity")) is not list or len(receipt["affinity"]) != 2 or len(set(receipt["affinity"])) != 2:
        raise ValueError("two-CPU pin missing")
    if receipt.get("commit") not in FROZEN_SOURCE_COMMITS:
        raise ValueError("unrecognized historical source commit")
    if (type(receipt.get("source_sha256")) is not dict or
            receipt["source_sha256"] != FROZEN_SOURCE_SHA256):
        raise ValueError("pinned historical source identities mismatch")
    if receipt.get("fixture_sha256") != digest({
        "texts": benchmark.TEXTS, "pairs": benchmark.PAIRS
    }):
        raise ValueError("fixture identity mismatch")
    prepared = benchmark.make_prepared()
    compiled = tuple(benchmark.compile_context_sets(p) for p in prepared)
    count, original_digest = benchmark.reference_digest(prepared, compiled)
    if (receipt.get("reference_checks"), receipt.get("reference_sha256")) != (
        count, original_digest
    ):
        raise ValueError("feature parity evidence mismatch")
    if (receipt.get("context_count"), receipt.get("pair_count"), receipt.get("consumers")) != (64, 256, 4):
        raise ValueError("cohort dimensions changed")
    runs = receipt.get("runs")
    if type(runs) is not dict or set(runs) != {
        "warm_four", "build_included_four", "one_off_pair"
    }:
        raise ValueError("benchmark arms differ from protocol")
    timings = {}
    for key, row in runs.items():
        if type(row) is not dict:
            raise ValueError("missing row")
        a, b = row.get("baseline_ns"), row.get("candidate_ns")
        if (type(a) is not list or type(b) is not list or
                len(a) != 9 or len(b) != 9 or
                any(type(x) is not int or x <= 0 for x in a + b)):
            raise ValueError("raw timing observations invalid")
        med_a, med_b = statistics.median(a), statistics.median(b)
        if (row.get("baseline_median_ns") != med_a or
                row.get("candidate_median_ns") != med_b or
                row.get("baseline_over_candidate") != med_a / med_b):
            raise ValueError("timing summary does not match raw observations")
        timings[key] = {"baseline_ns": a, "candidate_ns": b}
    if receipt.get("raw_timing_sha256") != digest(timings):
        raise ValueError("original timing digest mismatch")
    return {key: runs[key]["baseline_over_candidate"] for key in runs}


class ReceiptAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads((HERE / "receipt_032.json").read_text())

    def test_unmodified_receipt_passes(self):
        result = audit(self.original)
        self.assertEqual(len(result), 3)

    def test_independent_unplanned_replay_passes(self):
        replay = json.loads((HERE / "receipt_032_replay1.json").read_text())
        result = audit(replay)
        self.assertEqual(set(result), {
            "warm_four", "build_included_four", "one_off_pair"
        })
        self.assertNotEqual(
            replay["raw_timing_sha256"], self.original["raw_timing_sha256"]
        )
        self.assertEqual(
            replay["source_sha256"], self.original["source_sha256"]
        )
        self.assertEqual(
            replay["reference_sha256"], self.original["reference_sha256"]
        )

    def test_all_other_completed_benchmark_runs_are_audited(self):
        archive = json.loads((HERE / "REPLAYS_032.json").read_text())
        self.assertEqual(archive["study"], "EXP032")
        self.assertEqual(archive["kind"], "unplanned-complete-replays")
        runs = archive["replays"]
        self.assertEqual({row["run_id"] for row in runs}, {
            49369967612, 49369981815, 49370192011,
            49370201949, 49370245688,
        })
        self.assertEqual(len(runs), 5)
        for row in runs:
            with self.subTest(run=row["run_id"]):
                receipt = row["receipt"]
                self.assertEqual(receipt["source_sha256"],
                                 self.original["source_sha256"])
                self.assertEqual(receipt["reference_sha256"],
                                 self.original["reference_sha256"])
                self.assertEqual(len(audit(receipt)), 3)

    def test_archived_replay_timing_mutation_fails(self):
        archive = json.loads((HERE / "REPLAYS_032.json").read_text())
        changed = copy.deepcopy(archive["replays"][0]["receipt"])
        changed["runs"]["warm_four"]["candidate_ns"][0] += 1
        with self.assertRaises(ValueError):
            audit(changed)

    def test_mutated_timing_fails(self):
        x = copy.deepcopy(self.original)
        x["runs"]["warm_four"]["candidate_ns"][0] += 1
        with self.assertRaises(ValueError):
            audit(x)

    def test_mutated_median_fails(self):
        x = copy.deepcopy(self.original)
        x["runs"]["one_off_pair"]["candidate_median_ns"] += 1
        with self.assertRaises(ValueError):
            audit(x)

    def test_mutated_cohort_fails(self):
        x = copy.deepcopy(self.original)
        x["pair_count"] = 255
        with self.assertRaises(ValueError):
            audit(x)

    def test_mutated_source_fails(self):
        x = copy.deepcopy(self.original)
        x["source_sha256"]["src/tokenizer_engine/context_sets.py"] = "0"*64
        with self.assertRaises(ValueError):
            audit(x)

    def test_mutated_feature_digest_fails(self):
        x = copy.deepcopy(self.original)
        x["reference_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            audit(x)

    def test_mutated_cpu_fails(self):
        x = copy.deepcopy(self.original)
        x["affinity"] = [0]
        with self.assertRaises(ValueError):
            audit(x)

    def test_hash_seed_or_commit_fails(self):
        for key, value in (
            ("hashseed", "1"), ("commit", "unknown"), ("commit", "f"*40)
        ):
            x = copy.deepcopy(self.original)
            x[key] = value
            with self.assertRaises(ValueError):
                audit(x)


if __name__ == "__main__":
    unittest.main()
