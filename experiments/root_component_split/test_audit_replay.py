"""EXP050 incidental completed identical-source original receipt controls."""
import copy
import json
from pathlib import Path
import unittest

from audit_replay import audit_replay_file, audit_replay


SOURCE=Path(__file__).with_name("replay_050_01.json")


class IncidentalFullReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(SOURCE.read_text(encoding="utf-8"))

    def reject(self,fn,*,strict=False):
        altered=copy.deepcopy(self.original)
        fn(altered)
        with self.assertRaisesRegex(ValueError,"EXP050 evidence"):
            audit_replay(altered,strict_sha=strict,source_check=False)

    def test_exact_incidental_complete_unpooled_source_receipt(self):
        self.assertEqual(audit_replay_file(source_check=True),{
            "incidental_full_arms":2,
            "original_checkout_verified":True,
            "original_outcomes_same":True,
            "separate_raw_receipt_preserved":True,
            "preregistered_second_trial":False,
        })

    def test_forged_source_commit_rejected(self):
        self.reject(lambda x:x.update(source_commit="0"*40))

    def test_original_negative_giant_guard_rejected_if_removed(self):
        self.reject(lambda x:x["arms"][1].update(giant_component_warning=False))

    def test_changed_valid_test_support_rejected(self):
        self.reject(lambda x:x["arms"][0]["connected"].update(
            eligible_test_compounds=100))

    def test_original_manifest_identity_change_rejected(self):
        self.reject(lambda x:x["arms"][0]["original"].update(
            input_manifest_sha256="wrong"))

    def test_whole_receipt_sha_required_even_when_other_fields_unchanged(self):
        self.reject(lambda x:x.update(platform="forged"),strict=True)


if __name__=="__main__":
    unittest.main()
