"""EXP050 independent original receipt, source pin and corruption tests."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_file, independent_original_audit

RECEIPT=Path(__file__).with_name("receipt_050.json")


class OriginalReceiptControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(RECEIPT.read_text(encoding="utf-8"))

    def reject(self, change, *, strict=False):
        altered=copy.deepcopy(self.original)
        change(altered)
        with self.assertRaisesRegex(ValueError,"EXP050 evidence"):
            independent_original_audit(
                altered, strict_sha=strict, source_check=False,
                recompute=True,
            )

    def test_exact_source_and_original_comparison_recompute(self):
        self.assertEqual(audit_file(source_check=True,recompute=True),{
            "arms":2,"original_source_verified":True,
            "independently_recomputed":True,"strict_original_sha":True,
            "isolated_retention":"244/360 -> 360/360",
            "giant_result":"rejected_no_test_compounds",
            "real_swedish_gold_tested":False,
        })

    def test_original_manifest_forgery_rejected(self):
        self.reject(lambda d:d["arms"][0]["original"].update(
            input_manifest_sha256="0"*64))

    def test_component_assignment_digest_forgery_rejected(self):
        self.reject(lambda d:d["arms"][0].update(
            component_assignments_sha256="0"*64))

    def test_giant_proof_cannot_be_promoted(self):
        self.reject(lambda d:d["arms"][1].update(
            giant_component_warning=False))

    def test_giant_test_compound_support_forgery_rejected(self):
        self.reject(lambda d:d["arms"][1]["connected"].update(
            eligible_test_compounds=1))

    def test_legacy_original_exclusion_count_cannot_be_rewritten(self):
        self.reject(lambda d:d["arms"][0]["original"].update(
            excluded_source_rows=0))

    def test_compound_coverage_inflation_rejected(self):
        self.reject(lambda d:d["arms"][0]["connected"].update(
            eligible_test_compounds=80))

    def test_salt_change_rejected(self):
        self.reject(lambda d:d.update(salt="optimistically_reassigned"))

    def test_threshold_retrofit_rejected(self):
        self.reject(lambda d:d["thresholds"].update(min_compounds=1))

    def test_recomputed_record_still_fails_strict_sha_if_modified(self):
        self.reject(lambda d:d["arms"][0].update(
            connected_assignments_sha256="0"*64),strict=True)

    def test_original_source_identity_rejected(self):
        self.reject(lambda d:d.update(source_commit="0"*40))

    def test_full_source_disjointness_claim_required(self):
        self.reject(lambda d:d["arms"][0].update(
            source_root_disjoint=False))

    def test_nonpublisher_kind_required(self):
        self.reject(lambda d:d["arms"][0].update(
            no_real_source_bytes=False))


if __name__=="__main__":
    unittest.main()
