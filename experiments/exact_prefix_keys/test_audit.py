"""EXP046 — Independent original receipt and corruption controls."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_data, audit_file, independent_pair_hash

RECEIPT = Path(__file__).with_name("receipt_046.json")


class OriginalReceiptControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(RECEIPT.read_text(encoding="utf-8"))

    def reject(self, mutate, *, strict=False):
        data=copy.deepcopy(self.original)
        mutate(data)
        with self.assertRaisesRegex(ValueError,"EXP046 evidence"):
            audit_data(data,strict_original=strict)

    def test_exact_frozen_original_receipt_and_source_recomputation(self):
        self.assertEqual(audit_file(check_sources=True,recompute=True),{
            "arms":3,"original_pairs":27,"strict_sha":True,
            "source_checked":True,"recomputed_public":True,
            "dense_gate_passed":True,"default_promoted":False})

    def test_nonmedian_raw_value_rejected(self):
        self.reject(lambda d:d["arms"][0]["raw_pairs"][0].update(
            ordered_ns=d["arms"][0]["raw_pairs"][0]["ordered_ns"]+37))

    def test_raw_and_rehashed_pair_original_rejected(self):
        def replace(d):
            p=d["arms"][2]["raw_pairs"][0]
            p["prefix_ns"]+=13
            p["pair_sha256"]=independent_pair_hash(
                d["arms"][2]["name"],0,p["order"],
                p["ordered_ns"],p["prefix_ns"])
        self.reject(replace,strict=True)

    def test_forged_source_identity_rejected(self):
        self.reject(lambda d:d.update(source_commit="0"*40))

    def test_forged_fixture_sha_rejected(self):
        self.reject(lambda d:d["arms"][1].update(fixture_sha256="bad"))

    def test_missing_original_timing_rejected(self):
        self.reject(lambda d:d["arms"][2]["raw_pairs"].pop())

    def test_wrong_alternation_rejected(self):
        self.reject(lambda d:d["arms"][0]["raw_pairs"].reverse())

    def test_forged_better_dense_result_rejected(self):
        self.reject(lambda d:d["arms"][1].update(incremental_speedup=5.0))

    def test_dropped_sparse_regression_rejected(self):
        self.reject(lambda d:d["arms"][0].update(incremental_speedup=1.0))

    def test_false_cpu_affinity_rejected(self):
        self.reject(lambda d:d.update(cpu_affinity=[0,1,2]))

    def test_false_hash_seed_rejected(self):
        self.reject(lambda d:d.update(hashseed="123"))

    def test_forged_output_identity_rejected(self):
        self.reject(lambda d:d["arms"][1].update(
            public_identity_sha256="bad"),strict=True)

    def test_false_parity_rejected(self):
        self.reject(lambda d:d["arms"][0].update(full_public_identity_equal=False))

    def test_wrong_work_count_rejected(self):
        self.reject(lambda d:d["arms"][1].update(atomic_evaluations=1))


if __name__=="__main__":
    unittest.main()
