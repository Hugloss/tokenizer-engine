"""WSD013 independent original source/receipt integrity mutation controls."""

import copy
import hashlib
import json
import unittest

from audit import (
    HERE, CANDIDATE_COMMIT, LEGACY_COMMIT, NEW_OUTCOME_SHA,
    OLD_OUTCOME_SHA, audit, canonical, inspect,
)


class WSD013AuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legacy0=json.loads((HERE/"legacy_013_seed0.json").read_text())
        cls.candidate0=json.loads((HERE/"receipt_WSD013_seed0.json").read_text())
        cls.legacy123=json.loads((HERE/"legacy_013_seed123.json").read_text())
        cls.candidate123=json.loads((HERE/"receipt_WSD013_seed123.json").read_text())

    def test_both_original_exact_git_source_receipts(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                result=audit(seed)
                self.assertEqual(result["source_counterfactual_cases"],38)
                self.assertEqual(result["positive_preserved"],12)
                self.assertEqual(result["total_prevented_false_selections"],21)
                self.assertEqual(result["original_boundary_correct"],21)
                self.assertEqual(result["revised_boundary_correct"],38)
                self.assertEqual(result["original_disjoint_correct"],17)
                self.assertEqual(result["revised_disjoint_correct"],38)
                self.assertEqual(result["baseline_commit"],LEGACY_COMMIT)
                self.assertEqual(result["candidate_commit"],CANDIDATE_COMMIT)
        self.assertEqual(self.legacy0["original_outcome_sha256"],OLD_OUTCOME_SHA)
        self.assertEqual(self.candidate0["all_comparisons_sha256"],NEW_OUTCOME_SHA)
        self.assertEqual(
            self.legacy0["all_original_predictions"],
            self.legacy123["all_original_predictions"]
        )
        self.assertEqual(
            self.candidate0["all_original_comparisons"],
            self.candidate123["all_original_comparisons"]
        )

    def test_single_unselected_raw_observation_tampering_is_rejected(self):
        changed=copy.deepcopy(self.candidate0)
        changed["all_original_comparisons"][18]["boundary_reason"]="fabricated"
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(self.legacy0,changed)

    def test_original_preimplementation_prediction_tampering_rejected(self):
        prior=copy.deepcopy(self.legacy0)
        prior["all_original_predictions"][0]["predicted"]=None
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(prior,self.candidate0)

    def test_same_size_but_forged_gold_gate_labels_rejected(self):
        changed=copy.deepcopy(self.candidate0)
        changed["all_original_comparisons"][0]["boundary_expected"]=None
        changed["all_comparisons_sha256"]=hashlib.sha256(
            canonical(changed["all_original_comparisons"])).hexdigest()
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(self.legacy0,changed)

    def test_missing_original_case_and_selected_result_rejected(self):
        changed=copy.deepcopy(self.candidate0)
        changed["all_original_comparisons"].pop()
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(self.legacy0,changed)

    def test_forged_source_implementation_fingerprint_rejected(self):
        changed=copy.deepcopy(self.candidate0)
        changed["source_sha256"]["src/tokenizer_engine/contextual_cues.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"Git source fingerprint"):
            inspect(self.legacy0,changed)

    def test_changed_frozen_original_lexical_rule_input_sha_rejected(self):
        changed=copy.deepcopy(self.candidate0)
        changed["original_rules_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"identity changed"):
            inspect(self.legacy0,changed)

    def test_forged_history_commit_and_hashseed_rejected(self):
        changed=copy.deepcopy(self.candidate0)
        changed["original_preimplementation_head"]="0"*40
        with self.assertRaisesRegex(ValueError,"identity changed"):
            inspect(self.legacy0,changed)
        changed=copy.deepcopy(self.candidate0)
        changed["hash_seed"]="unknown"
        with self.assertRaisesRegex(ValueError,"seed/run identity changed"):
            inspect(self.legacy0,changed)

    def test_false_nonoverlap_or_conflict_coverage_rejected(self):
        changed=copy.deepcopy(self.candidate0)
        changed["all_original_comparisons"][30]["suppressed"]=[]
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(self.legacy0,changed)
        changed=copy.deepcopy(self.candidate0)
        changed["all_original_comparisons"][35]["disjoint_predicted"]="drive"
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(self.legacy0,changed)

    def test_forged_positives_or_category_summaries_rejected(self):
        changed=copy.deepcopy(self.candidate123)
        changed["original_positive_preserved"]=11
        with self.assertRaisesRegex(ValueError,"complete safety denominator"):
            inspect(self.legacy123,changed)
        changed=copy.deepcopy(self.candidate123)
        changed["per_group"]["vertical"]["legacy_unsafe"]=0
        with self.assertRaisesRegex(ValueError,"per-group"):
            inspect(self.legacy123,changed)

    def test_original_frozen_nonblind_linguistic_scope_preserved(self):
        self.assertEqual(
            self.candidate0["scope"],
            "first_party_authored_source_evidence_safety_not_semantic_accuracy",
        )
        self.assertTrue(self.candidate0["preregistered_safety_gate_passed"])
        self.assertNotEqual(
            self.legacy0["source_sha256"]["src/tokenizer_engine/contextual_cues.py"],
            self.candidate0["source_sha256"]["src/tokenizer_engine/contextual_cues.py"],
        )


if __name__=="__main__":
    unittest.main()
