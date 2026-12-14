"""EXP046 separate incidental full receipt corruption controls."""
import copy
import json
from pathlib import Path
import unittest

from audit_replay import audit_replay,replay_data
from audit import independent_pair_hash


REPLAY=Path(__file__).with_name("receipt_046_replay1.json")


class IncidentalReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(REPLAY.read_text(encoding="utf-8"))

    def reject(self,fn,*,strict=False):
        changed=copy.deepcopy(self.original)
        fn(changed)
        with self.assertRaisesRegex(ValueError,"EXP046 evidence"):
            replay_data(changed,strict_sha=strict)

    def test_exact_complete_replay_and_original_source(self):
        self.assertEqual(audit_replay(check_sources=True),{
            "incidental_pairs":27,"arms":3,"source_checked":True,
            "strict_replay_sha":True,"pooled_with_primary":False})

    def test_nonmedian_sample_corruption_rejected(self):
        self.reject(lambda d:d["arms"][0]["raw_pairs"][0].update(
            ordered_ns=d["arms"][0]["raw_pairs"][0]["ordered_ns"]+41))

    def test_raw_and_hash_original_rejected(self):
        def change(d):
            p=d["arms"][1]["raw_pairs"][0]
            p["prefix_ns"]+=31
            p["pair_sha256"]=independent_pair_hash(
                d["arms"][1]["name"],0,p["order"],
                p["ordered_ns"],p["prefix_ns"])
        self.reject(change,strict=True)

    def test_wrong_replay_source_identity_rejected(self):
        self.reject(lambda d:d.update(source_commit="0"*40))

    def test_forged_dense_gain_rejected(self):
        self.reject(lambda d:d["arms"][1].update(incremental_speedup=5.0))

    def test_missing_round_rejected(self):
        self.reject(lambda d:d["arms"][0]["raw_pairs"].pop())

    def test_changed_public_digest_rejected(self):
        self.reject(lambda d:d["arms"][0].update(public_identity_sha256="wrong"))

    def test_false_cpu_budget_rejected(self):
        self.reject(lambda d:d.update(cpu_affinity=[0,1,2]))


if __name__=="__main__":
    unittest.main()
