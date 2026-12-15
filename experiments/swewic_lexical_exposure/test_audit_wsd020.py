"""WSD020 administrative-only renumbering and no-source negative controls."""
import copy
import json
from pathlib import Path
import unittest

from audit_wsd020 import audit_wrapper_file,verify_wrapper,EXPECTED


ROOT=Path(__file__).resolve().parents[2]
WRAPPER=ROOT/"experiments/swewic_lexical_exposure/receipt_WSD020.json"


class CanonicalWSD020IdentityTests(unittest.TestCase):
    def original(self):
        return json.loads(WRAPPER.read_text(encoding="utf-8"))

    def test_exact_original_source_receipt_and_distinct_WSD019_ownership(self):
        result=audit_wrapper_file()
        self.assertEqual(result["canonical_study"],"WSD020")
        self.assertTrue(result["original_study_receipt_integrity"])
        self.assertEqual(result["independently_recounted_original_flags"],1500)
        self.assertFalse(result["model_promoted"])

    def test_source_pinned_original_sha_cannot_be_substituted(self):
        data=self.original()
        data["original_receipt_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"WSD020 administrative"):
            verify_wrapper(data)

    def test_naming_cannot_be_retroactively_changed(self):
        data=self.original()
        data["original_measurement_study_label"]="WSD020"
        with self.assertRaises(ValueError):
            verify_wrapper(data)

    def test_sourcegap_WSD019_is_separate_from_original_exposure(self):
        self.assertIn("WSD019 source-gap safety",EXPECTED["separate_other_study"])
        data=self.original()
        data["separate_other_study"]="same experiment"
        with self.assertRaises(ValueError):
            verify_wrapper(data)

    def test_cannot_pretend_new_model_or_new_independent_experiment(self):
        data=self.original()
        data["new_model_qualified"]=True
        with self.assertRaises(ValueError):
            verify_wrapper(data)
        data=self.original()
        data["new_experiment_performed_for_renumbering"]=True
        with self.assertRaises(ValueError):
            verify_wrapper(data)

    def test_no_private_content_added_by_administrative_receipt(self):
        data=self.original()
        self.assertEqual(data,EXPECTED)
        self.assertFalse(data["raw_swedish_publisher_text_committed"])
        self.assertFalse(data["original_model_weights_committed"])
        for key in data:
            self.assertNotIn("sentence",key)
            self.assertNotIn("focus_surface",key)


if __name__=="__main__":
    unittest.main()
