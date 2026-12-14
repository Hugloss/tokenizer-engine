"""EXP031 replay evidence: every original source-identical timing preserved."""

import copy
import json
from pathlib import Path
import unittest

from audit_replays import audit_replays, audit_replays_object


DIR = Path(__file__).resolve().parent


class Exp031ReplayAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((DIR / "REPLAYS_031.json").read_text())

    def test_all_unplanned_complete_original_timing_replays(self):
        result = audit_replays_object(self.data)
        self.assertEqual(result["original_unplanned_replays"], 6)
        self.assertEqual(result["replay_raw_timing_samples"], 648)
        self.assertEqual(result["replay_complete_public_equalities"], 2640)
        self.assertTrue(result["all_replay_guards_passed"])
        self.assertTrue(result["original_source_hashes_identical"])

    def test_source_pin_changes_fail(self):
        bad = copy.deepcopy(self.data)
        bad["frozen_original_candidate_source_sha256"]["new_shared_factory"] = "0"*64
        with self.assertRaisesRegex(ValueError, "source hash"):
            audit_replays_object(bad)

    def test_missing_one_original_replay_fails(self):
        bad = copy.deepcopy(self.data)
        bad["unplanned_replays"].pop()
        with self.assertRaisesRegex(ValueError, "Missing"):
            audit_replays_object(bad)

    def test_fake_run_id_fails(self):
        bad = copy.deepcopy(self.data)
        bad["unplanned_replays"][0]["run_id"] = 1
        with self.assertRaisesRegex(ValueError, "identity"):
            audit_replays_object(bad)

    def test_different_candidate_source_fails(self):
        bad = copy.deepcopy(self.data)
        bad["unplanned_replays"][2]["receipt"]["candidate_commit"] = "0"*40
        with self.assertRaisesRegex(ValueError, "commit mismatch"):
            audit_replays_object(bad)

    def test_forged_one_early_timing_triplet_fails(self):
        bad = copy.deepcopy(self.data)
        bad["unplanned_replays"][0]["receipt"]["scenarios"][0]["timing_triplets_ns"].pop()
        with self.assertRaisesRegex(ValueError, "nine"):
            audit_replays_object(bad)

    def test_false_guaranteed_performance_gate_fails(self):
        bad = copy.deepcopy(self.data)
        bad["unplanned_replays"][0]["receipt"]["passes_frozen_reuse_guard"] = False
        with self.assertRaisesRegex(ValueError, "total original evidence"):
            audit_replays_object(bad)

    def test_wrong_output_equalities_fail(self):
        bad = copy.deepcopy(self.data)
        bad["unplanned_replays"][1]["receipt"]["all_exact_cases"] -= 1
        with self.assertRaisesRegex(ValueError, "total original evidence"):
            audit_replays_object(bad)


if __name__ == "__main__":
    unittest.main()
