"""Source-pinned negative EXP044 receipt and corruption controls."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_data,audit_file,independent_pair_digest


SOURCE=Path(__file__).with_name("receipt_044.json")


class OriginalFailureEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(SOURCE.read_text(encoding="utf-8"))

    def reject(self,fn,*,strict=False):
        altered=copy.deepcopy(self.original)
        fn(altered)
        with self.assertRaisesRegex(ValueError,"EXP044 evidence"):
            audit_data(altered,strict_original=strict)

    def test_exact_frozen_negative_result_and_restored_source(self):
        self.assertEqual(audit_file(check_sources=True),{
            "original_pairs":27,"arms":3,"original_source_checked":True,
            "strict_original_sha":True,"dense_threshold_1_05":"failed",
            "production_candidate_promoted":False})

    def test_nonmedian_raw_timing_corruption_rejected(self):
        self.reject(lambda d:d["arms"][0]["raw_pairs"][0].update(
            ordered_ns=d["arms"][0]["raw_pairs"][0]["ordered_ns"]+17))

    def test_both_raw_and_pair_hash_corrupted_original_rejected(self):
        def mutate(d):
            p=d["arms"][2]["raw_pairs"][0]
            p["floor_ns"]+=123
            p["pair_sha256"]=independent_pair_digest(
                d["arms"][2]["name"],0,p["order"],
                p["ordered_ns"],p["floor_ns"])
        self.reject(mutate,strict=True)

    def test_forged_speedup_rejected(self):
        self.reject(lambda d:d["arms"][1].update(incremental_speedup=5.0))

    def test_missing_original_round_rejected(self):
        self.reject(lambda d:d["arms"][2]["raw_pairs"].pop())

    def test_round_order_corruption_rejected(self):
        self.reject(lambda d:d["arms"][1]["raw_pairs"].reverse())

    def test_false_hash_seed_rejected(self):
        self.reject(lambda d:d.update(hashseed="123"))

    def test_false_cpu_budget_rejected(self):
        self.reject(lambda d:d.update(cpu_affinity=[0,1,2]))

    def test_false_source_commit_rejected(self):
        self.reject(lambda d:d.update(source_commit="0"*40))

    def test_changed_frozen_fixture_rejected(self):
        self.reject(lambda d:d["arms"][0].update(fixture_sha256="bad"))

    def test_forged_full_parity_rejected(self):
        self.reject(lambda d:d["arms"][0].update(
            all_full_public_results_equal=False))

    def test_forged_work_count_rejected(self):
        self.reject(lambda d:d["arms"][1].update(atomic_evaluations=3))

    def test_forged_above_threshold_result_rejected(self):
        self.reject(lambda d:d["arms"][1].update(incremental_speedup=1.1),
                    strict=True)


if __name__=="__main__":
    unittest.main()
