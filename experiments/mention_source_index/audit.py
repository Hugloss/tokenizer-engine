"""EXP037 independent exact raw-receipt auditor and corruption tests.

The original source hashes are pinned to exact tested checkout rather than
later mutable main files. Audit summaries and 9 paired times per arm without
re-running or changing the benchmark acceptance population.
"""
import copy
import hashlib
import json
from pathlib import Path
import statistics
import unittest

from . import benchmark as reference

HERE = Path(__file__).resolve().parent
ORIGINAL_RUN = 49373267260
ORIGINAL_CHECKOUT = "9b8f401e59cc2af41cb05202b24b7f76ea28715e"
ORIGINAL_JOBS = frozenset((151951595248, 151951596017))
ORIGINAL_SOURCE = {
    "experiments/mention_source_index/benchmark.py":
        "a75cfdbedd7328ec15207faa4fb01c9ece3572fd74d2bcd954e85e77d7d9584d",
    "src/tokenizer_engine/context_document_index.py":
        "fb34fe16432a39999bf1b36e88460d31e41f83097189895aa6908a81aa87cc43",
    "src/tokenizer_engine/context_features.py":
        "2d3e80866d904f3b5316be081905efb10e8874dee55f28bc13631beb13459624",
    "src/tokenizer_engine/sense_router.py":
        "5ba895b989b84e34bdb9986097fddbe9f6c5daba8806068b23adf5202943c94b",
}
FIXTURE_SHA256 = "eefb9b6fc4d51bcaa0cc214aab76628ebe30afb5db76175642533bd8958cacbb"
CONTEXT_SHA256 = "21025300ad4bcf829908a6104599485e6f2c7bdd3857c3fea65d4f1af8eba555"
PARITY_SHA256 = "3cd7a376289ba583f03db416b5e1cd8ad4c7e114282afa7b9c4bf19b9199ed95"
SCENARIOS = frozenset(("warm_many", "cold_many", "cold_one"))
ARMS = frozenset(("direct", "indexed"))


def digest(obj):
    return hashlib.sha256(reference.canonical(obj)).hexdigest()


def audit_one(receipt):
    if type(receipt) is not dict or receipt.get("study") != "EXP037":
        raise ValueError("invalid study")
    if receipt.get("checkout") != ORIGINAL_CHECKOUT:
        raise ValueError("original exact checkout identity changed")
    if receipt.get("source_sha256") != ORIGINAL_SOURCE:
        raise ValueError("source identity mismatch")
    if (receipt.get("protocol"), receipt.get("python")) != (1, "3.11.18"):
        raise ValueError("protocol/Python changed")
    if receipt.get("hashseed") not in ("0", "123"):
        raise ValueError("not a preregistered seed")
    cpus=receipt.get("cpus")
    if (type(cpus) is not list or len(cpus) != 2 or
            not all(type(c) is int and c >= 0 for c in cpus) or
            len(set(cpus)) != 2):
        raise ValueError("not exactly two CPU cores")
    if ((receipt.get("clauses"), receipt.get("mentions"),receipt.get("words"))
            != (768,128,2112)):
        raise ValueError("workload dimensions changed")
    if receipt.get("fixture_sha256") != FIXTURE_SHA256:
        raise ValueError("fixture identity mismatch")
    if receipt.get("context_sha256") != CONTEXT_SHA256:
        raise ValueError("source document identity mismatch")
    if (receipt.get("parity_checks"),receipt.get("parity_sha256")) != (
        128,PARITY_SHA256):
        raise ValueError("complete source result parity lost")

    runs=receipt.get("runs")
    if type(runs) is not dict or set(runs) != SCENARIOS:
        raise ValueError("not all original scenarios retained")
    raw={}
    ratios={}
    for name,row in runs.items():
        if type(row) is not dict or set(row) != {
            "raw_ns","median_ns","direct_over_indexed"
        }:
            raise ValueError("scenario summary malformed")
        values=row["raw_ns"]
        if type(values) is not dict or set(values) != ARMS:
            raise ValueError("scenario missing arm")
        for arm in ARMS:
            original=values[arm]
            if (type(original) is not list or len(original) != 9 or
                    any(type(x) is not int or x <= 0 for x in original)):
                raise ValueError("raw timings malformed")
        medians={arm:statistics.median(values[arm]) for arm in ARMS}
        if medians != row["median_ns"]:
            raise ValueError("median does not match preserved raw samples")
        ratio=medians["direct"]/medians["indexed"]
        if row["direct_over_indexed"] != ratio:
            raise ValueError("speedup summary does not match observed times")
        raw[name]=values
        ratios[name]=ratio
    if receipt.get("raw_timing_sha256") != digest(raw):
        raise ValueError("raw timings digest changed")
    return ratios


def audit_bundle(bundle):
    if type(bundle) is not dict or bundle.get("study") != "EXP037":
        raise ValueError("bundle identity invalid")
    if (bundle.get("kind"),bundle.get("run_id"),bundle.get("checkout")) != (
        "preregistered-exact-checkout",ORIGINAL_RUN,ORIGINAL_CHECKOUT):
        raise ValueError("run provenance missing")
    rows=bundle.get("receipts")
    if type(rows) is not list or len(rows) != 2:
        raise ValueError("both original job receipts required")
    if frozenset(row.get("job_id") for row in rows) != ORIGINAL_JOBS:
        raise ValueError("source job IDs differ")
    if set(row.get("receipt",{}).get("hashseed") for row in rows) != {"0","123"}:
        raise ValueError("both independent seed jobs required")
    results={x["receipt"]["hashseed"]:audit_one(x["receipt"]) for x in rows}
    for seed,ratios in results.items():
        if ratios["cold_many"] <= 1.05:
            raise ValueError(f"qualified cold batch gate failed: seed {seed}")
        if ratios["cold_one"] >= 1:
            raise ValueError(f"one-off cold regression not preserved: seed {seed}")
    return results


def audit_original():
    return audit_bundle(json.loads((HERE/"RECEIPTS_037.json").read_text()))


class SourceIndexReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads((HERE/"RECEIPTS_037.json").read_text())

    def test_all_original_runs_audit(self):
        actual=audit_original()
        self.assertEqual(set(actual),{"0","123"})
        self.assertGreater(actual["0"]["cold_many"],1.05)
        self.assertLess(actual["123"]["cold_one"],1.0)

    def test_raw_timing_corruption_fails(self):
        x=copy.deepcopy(self.fixture)
        x["receipts"][0]["receipt"]["runs"]["warm_many"]["raw_ns"]["indexed"][0]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_median_corruption_fails(self):
        x=copy.deepcopy(self.fixture)
        x["receipts"][1]["receipt"]["runs"]["cold_many"]["median_ns"]["direct"]+=1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_source_or_fixture_corruption_fails(self):
        for key in ("source_sha256","context_sha256","fixture_sha256",
                    "parity_sha256","checkout"):
            x=copy.deepcopy(self.fixture)
            x["receipts"][0]["receipt"][key]="invalid"
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_missing_arm_and_sample_fails(self):
        x=copy.deepcopy(self.fixture)
        del x["receipts"][0]["receipt"]["runs"]["warm_many"]["raw_ns"]["indexed"]
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.fixture)
        x["receipts"][0]["receipt"]["runs"]["warm_many"]["raw_ns"]["indexed"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_seed_and_two_cpu_invariants(self):
        for key,value in (("hashseed","5"),("cpus",[0]),
                          ("python","different")):
            x=copy.deepcopy(self.fixture)
            x["receipts"][0]["receipt"][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_no_dropped_seed_or_original_job(self):
        x=copy.deepcopy(self.fixture)
        x["receipts"].pop()
        with self.assertRaises(ValueError):
            audit_bundle(x)
        x=copy.deepcopy(self.fixture)
        x["receipts"][0]["job_id"]=0
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_wrong_workload_dimensions_or_parity_count(self):
        for key,value in (("words",2111),("mentions",127),
                          ("parity_checks",127),("clauses",767)):
            x=copy.deepcopy(self.fixture)
            x["receipts"][1]["receipt"][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit_bundle(x)

    def test_frozen_original_source_pins_are_independent_of_future_code(self):
        self.assertEqual(len(ORIGINAL_SOURCE),4)
        self.assertEqual(len(audit_original()),2)


if __name__=="__main__":
    unittest.main()
